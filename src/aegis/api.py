"""Authenticated loopback API. The browser never receives the owner credential."""
from contextlib import asynccontextmanager, suppress
import asyncio
from datetime import timedelta
from hashlib import sha256
import json
import os
import secrets
from typing import Any, Literal
from uuid import uuid4

from fastapi import BackgroundTasks, Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import __version__
from .config import ROOT, WORKSPACE, Settings
from .fixtures import bootstrap
from .jobs import drain, enqueue
from .memory import citation, commit_import, preview_import, query_records, search, source_allowed
from .policy import D, score
from .research import evidence_value
from .store import DomainError, Store, digest, now
from .trading import account_create, decision, halt, portfolio, reserve_order
from .strategy_lab import Dataset as StrategyDataset, ResearchRequest as StrategyResearchRequest


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Envelope(BaseModel):
    request_id: str
    workspace_id: str
    data: dict[str,Any] | list[dict[str,Any]]
    meta: dict[str,Any]


class Temporal(Body):
    mode: Literal["current", "market_as_of", "system_as_of"] = "current"
    as_of: str | None = None


class BrainQuestion(Body):
    question: str = Field(min_length=10,max_length=4000)


class BrainPolicy(Body):
    enabled: bool


class PriceForecast(Body):
    dataset_id: str = Field(min_length=1, max_length=100)
    horizon: Literal[1, 5, 20] = 5
    one_way_cost_bps: str = "10"


class AngelCandles(Body):
    exchange: Literal["NSE","BSE","NFO","BFO","MCX"]
    symboltoken: str = Field(pattern=r"^[0-9]{1,20}$")
    interval: Literal["ONE_MINUTE","FIVE_MINUTE","FIFTEEN_MINUTE"] = "FIVE_MINUTE"
    fromdate: str = Field(pattern=r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")
    todate: str = Field(pattern=r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")


class AngelQuotes(Body):
    mode: Literal["FULL","OHLC","LTP"] = "FULL"
    exchangeTokens: dict[str,list[str]] = Field(min_length=1,max_length=5)

    @model_validator(mode="after")
    def token_limit(self):
        import re
        if not set(self.exchangeTokens)<={"NSE","BSE","NFO","BFO","MCX"}:raise ValueError("Unsupported exchange")
        tokens=[(exchange,token) for exchange,items in self.exchangeTokens.items() for token in items]
        if not 1<=len(tokens)<=50 or len(set(tokens))!=len(tokens) or any(not items for items in self.exchangeTokens.values()):raise ValueError("Use 1–50 unique exchange/token pairs")
        if any(not re.fullmatch(r"[0-9]{1,20}",token) for _,token in tokens):raise ValueError("Numeric instrument tokens required")
        return self


class Search(Body):
    query: str = Field(default="", max_length=4000)
    temporal: Temporal = Temporal()
    entity_ids: list[str] = Field(default_factory=list, max_length=100)
    instrument_ids: list[str] = Field(default_factory=list, max_length=100)
    evidence_classes: list[str] = Field(default_factory=list)
    limit: int = Field(default=30, ge=1, le=100)


class Investigation(Body):
    question: str = Field(min_length=1, max_length=4000)
    temporal: Temporal = Temporal()
    entity_ids: list[str] = Field(default_factory=list)
    budget: dict = Field(default_factory=dict)
    parent_id: str | None = None


class Import(Body):
    records: list[dict] = Field(min_length=1, max_length=1000)


class Commit(Body):
    preview_hash: str
    accept_quarantine: bool = False


class Portfolio(Body):
    name: str = Field(default="Research paper account", max_length=100)
    cash: str = "10000.00"


class Halt(Body):
    reason: str = Field(min_length=1, max_length=500)
    enabled: bool = True


class Policy(Body):
    current: Literal[0, 1]
    forecast_bps: str
    uncertainty_bps: str
    cost_bps: str
    exit_cost_bps: str
    margin_bps: str = "0"


class Experiment(Body):
    name: str = Field(default="Five-session earnings study", max_length=140)
    fixture: bool = True
    rows: list[dict] = Field(default_factory=list, max_length=100000)


class Capture(Body):
    source_id: str
    title: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1, max_length=2_000_000)
    source_available_at: str | None = None
    availability_precision: Literal["exact", "unknown", "upper_bound"] = "unknown"


class SourceConfiguration(Body):
    expected_version: int
    permissions: dict[str, bool]
    rights_attestation: str = Field(min_length=15, max_length=2000)
    dataset_scope: str = Field(min_length=3, max_length=500)


class Snapshot(Body):
    symbol: str = Field(pattern="^[A-Z.]{1,12}$")
    cutoff: str
    quotes: list[dict] = Field(max_length=20)
    event_ids: list[str] = Field(min_length=1, max_length=100)
    feed: Literal["fixture"] = "fixture"
    generation: int = Field(ge=1)


class Decision(Body):
    account_id: str
    snapshot_id: str
    forecast_bps: str
    uncertainty_bps: str
    cost_bps: str
    exit_cost_bps: str
    margin_bps: str = "0"
    forecast_id: str | None = None


class Forecast(Body):
    features: dict[str,str]
    symbol: str = Field(pattern="^[A-Z.]{1,12}$")
    cutoff: str
    features_available_at: str


class Dispatch(Body):
    decision_id: str
    quote: dict
    proxy_quote: dict
    dispatch_at: str


def create_app(settings=None):
    settings = settings or Settings.load()
    store = Store(settings.database_url)
    bootstrap(store)
    from .brain import initialize,checkpoint_experiences
    with store.transaction(WORKSPACE) as tx:
        initialize(tx)
        checkpoint_experiences(tx)

    @asynccontextmanager
    async def lifespan(app):
        from .brain import poll_loop
        from .paper_trial import poll_loop as paper_loop
        tasks=[]
        if settings.brain_enabled: tasks.append(asyncio.create_task(poll_loop(settings)))
        if settings.paper_enabled: tasks.append(asyncio.create_task(paper_loop(settings)))
        try:
            yield
        finally:
            for task in tasks:
                task.cancel()
                with suppress(asyncio.CancelledError): await task
            store.close()

    app = FastAPI(title="AEGIS", version=__version__, lifespan=lifespan,
                  docs_url="/docs", redoc_url=None)
    app.state.store, app.state.settings = store, settings
    from .company_api import router_for
    app.include_router(router_for(store, settings))

    @app.middleware("http")
    async def request_id(request, call_next):
        request.state.request_id = str(uuid4())
        try:
            length=int(request.headers.get("content-length", 0))
        except ValueError:
            return JSONResponse({"reason_code":"INVALID_CONTENT_LENGTH"},status_code=400)
        if length < 0 or length > 8_000_000:
            return JSONResponse({"reason_code": "REQUEST_TOO_LARGE"}, status_code=413)
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.exception_handler(DomainError)
    async def domain_error(request, error):
        return JSONResponse(dict(type=f"urn:aegis:problem:{error.code.lower()}", title=error.code,
            status=error.status, detail=error.detail, instance=request.url.path,
            request_id=request.state.request_id, reason_code=error.code), status_code=error.status,
            media_type="application/problem+json")

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, error):
        return JSONResponse(dict(type="urn:aegis:problem:validation", title="Invalid request", status=422,
            detail="Request fields did not match the published API contract", reason_code="VALIDATION_ERROR",
            errors=[dict(location=list(e["loc"]), message=e["msg"]) for e in error.errors()],
            instance=request.url.path, request_id=request.state.request_id), status_code=422, media_type="application/problem+json")

    def context(authorization: str = Header(default=""), x_workspace_id: str = Header(default=WORKSPACE)):
        if not secrets.compare_digest(authorization, "Bearer " + settings.token):
            raise DomainError("UNAUTHENTICATED", "An authenticated local owner session is required", 401)
        if x_workspace_id != WORKSPACE:
            raise DomainError("WORKSPACE_FORBIDDEN", "The local owner is not a member of that workspace", 403)
        return x_workspace_id

    def envelope(request, data, **meta):
        return dict(request_id=request.state.request_id, workspace_id=WORKSPACE, data=data,
                    meta=dict(profile=settings.profile, **meta))

    def mutate(request, scope, key, body, fn):
        with store.transaction(WORKSPACE) as tx:
            data = tx.command(scope, key, body, lambda: fn(tx))
        return envelope(request, data)

    @app.get("/v1/health")
    def health(request: Request):
        return dict(status="ok", version=__version__, specification_version="4.2", profile=settings.profile,
            database=store.engine.dialect.name, execution="fixture_only", live_execution="disabled",
            broker_paper="configured_not_exercised" if settings.broker_enabled else "unconfigured",
            market_stream="credentials_present_not_verified" if bool(os.getenv("APCA_API_KEY_ID")) else "unconfigured")

    @app.get("/v1/brain",response_model=Envelope,dependencies=[Depends(context)])
    def brain_state(request: Request):
        from .brain import overview
        with store.transaction(WORKSPACE) as tx:
            result=overview(tx,settings.brain_enabled)
            result["jobs"]=[j for j in tx.list("job") if j["kind"] in {"brain_ingest","brain_brief","brain_learn"}][-10:]
            result["resources"]=json.loads((ROOT/"config/free_resources.json").read_text(encoding="utf-8"))
            return envelope(request,result)

    @app.post("/v1/brain/refresh",status_code=202,response_model=Envelope,dependencies=[Depends(context)])
    def brain_refresh(request: Request,background: BackgroundTasks,idempotency_key: str=Header(default="")):
        from .brain import TREASURY,require
        def create(tx):
            require(tx,TREASURY,["analysis","storage"])
            return enqueue(tx,"brain_ingest",{})
        response=mutate(request,"brain-refresh",idempotency_key,{},create)
        background.add_task(drain,settings.database_url,WORKSPACE,response["data"]["id"],storage=settings.storage)
        return response

    @app.post("/v1/brain/policy",response_model=Envelope,dependencies=[Depends(context)])
    def brain_policy(body: BrainPolicy,request: Request,idempotency_key: str=Header(default="")):
        def update(tx):
            value=tx.get("setting","brain-policy",False) or dict(id="brain-policy")
            value.update(enabled=body.enabled,updated_at=now())
            tx.put("setting",value)
            tx.audit("BrainPollingPolicyChanged",dict(enabled=body.enabled))
            return value
        return mutate(request,"brain-policy",idempotency_key,body.model_dump(),update)

    @app.post("/v1/brain/research",status_code=202,response_model=Envelope,dependencies=[Depends(context)])
    def brain_research(body: BrainQuestion,request: Request,background: BackgroundTasks,idempotency_key: str=Header(default="")):
        response=mutate(request,"brain-research",idempotency_key,body.model_dump(),lambda tx:enqueue(tx,"brain_brief",body.model_dump()|{"budget":{"max_wall_seconds":240}}))
        background.add_task(drain,settings.database_url,WORKSPACE,response["data"]["id"])
        return response

    @app.post("/v1/brain/learn",status_code=202,response_model=Envelope,dependencies=[Depends(context)])
    def brain_learn(request: Request,background: BackgroundTasks,idempotency_key: str=Header(default="")):
        response=mutate(request,"brain-learn",idempotency_key,{},lambda tx:enqueue(tx,"brain_learn",{}))
        background.add_task(drain,settings.database_url,WORKSPACE,response["data"]["id"])
        return response

    @app.get("/v1/brain/research/{id}",response_model=Envelope,dependencies=[Depends(context)])
    def brain_report(id: str,request: Request):
        from .brain import brief_dependencies,brief_view
        with store.transaction(WORKSPACE) as tx:
            result=tx.get("brain_brief",id)
            brief_dependencies(tx,result)
            return envelope(request,brief_view(result))

    @app.get("/v1/workspace", response_model=Envelope, dependencies=[Depends(context)])
    def workspace(request: Request):
        with store.transaction(WORKSPACE) as tx:
            accounts = [portfolio(tx, a["id"]) for a in tx.list("account")]
            return envelope(request, dict(name="Research workspace", profile=settings.profile,
                accounts=accounts, decisions=tx.list("decision"), risks=tx.list("risk"), jobs=tx.list("job"),
                investigations=[i for i in tx.list("investigation") if all(
                    source_allowed(tx, tx.get("record", dep)["source_id"], "display") for dep in i.get("dependency_ids", []))],
                experiments=[{k:v for k,v in e.items() if k != "predictions"} for e in tx.list("experiment")],
                record_count=len(tx.list("record")), sources=tx.list("source"),
                quotes=[q for q in tx.list("quote") if source_allowed(tx,q["source_id"],"display")], feed_health=tx.list("feed_health"),
                external_acceptance=dict(stream="not_observed", paper_broker="not_exercised", tradingview="unverified")))

    @app.get("/v1/sources", response_model=Envelope, dependencies=[Depends(context)])
    def sources(request: Request):
        with store.transaction(WORKSPACE) as tx:
            return envelope(request, tx.list("source"))

    @app.post("/v1/strategy/datasets", response_model=Envelope, dependencies=[Depends(context)])
    def strategy_dataset(body: StrategyDataset, request: Request, idempotency_key: str = Header(default="")):
        from .strategy_lab import import_dataset
        return mutate(request,"strategy-dataset",idempotency_key,body.model_dump(),lambda tx:import_dataset(tx,body.model_dump()))

    @app.get("/v1/prices", response_model=Envelope, dependencies=[Depends(context)])
    def price_state(request: Request):
        from .price_forecast import catalogue
        with store.transaction(WORKSPACE) as tx:
            return envelope(request, catalogue(tx))

    @app.get("/v1/prices/watchlist", response_model=Envelope, dependencies=[Depends(context)])
    def price_watchlist(request: Request):
        from .price_forecast import reference_watchlist
        with store.transaction(WORKSPACE) as tx:
            return envelope(request, reference_watchlist(tx))

    @app.get("/v1/day-trading",response_model=Envelope,dependencies=[Depends(context)])
    def day_trading(request: Request):
        from .day_trading import view
        with store.transaction(WORKSPACE) as tx:return envelope(request,view(tx))

    @app.post("/v1/day-trading/revise",response_model=Envelope,dependencies=[Depends(context)])
    def day_revise(request: Request,idempotency_key: str=Header(default="")):
        from .day_trading import revise
        return mutate(request,"intraday-mandate",idempotency_key,{},revise)

    @app.post("/v1/day-trading/scan",response_model=Envelope,dependencies=[Depends(context)])
    def day_scan(request: Request,idempotency_key: str=Header(default="")):
        from .day_trading import save_scan
        return mutate(request,"intraday-scan",idempotency_key,{},save_scan)

    @app.post("/v1/broker-data/trading212/instruments",response_model=Envelope,dependencies=[Depends(context)])
    def t212_instruments(request: Request):
        from .broker_data import capture
        return envelope(request,capture(store,WORKSPACE,"trading212","instruments"))

    @app.post("/v1/broker-data/angelone/quotes",response_model=Envelope,dependencies=[Depends(context)])
    def angel_quotes(body: AngelQuotes,request: Request):
        from .broker_data import capture
        return envelope(request,capture(store,WORKSPACE,"angelone","quotes",body.model_dump()))

    @app.post("/v1/broker-data/angelone/candles",response_model=Envelope,dependencies=[Depends(context)])
    def angel_candles(body: AngelCandles,request: Request):
        from .broker_data import capture
        from datetime import datetime
        try:start,end=(datetime.strptime(v,"%Y-%m-%d %H:%M") for v in [body.fromdate,body.todate])
        except ValueError:raise DomainError("INVALID_DATE_RANGE","Use valid dates and times") from None
        if not timedelta(0)<end-start<=timedelta(days=5):raise DomainError("INVALID_DATE_RANGE","Request a positive range of at most five days")
        return envelope(request,capture(store,WORKSPACE,"angelone","candles",body.model_dump()))

    @app.get("/v1/paper-trial", response_model=Envelope, dependencies=[Depends(context)])
    def paper_trial(request: Request):
        from .paper_trial import view
        with store.transaction(WORKSPACE) as tx:
            return envelope(request, view(tx), scheduler_running=settings.paper_enabled)

    @app.post("/v1/paper-trial/start", response_model=Envelope, dependencies=[Depends(context)])
    def start_paper_trial(request: Request, idempotency_key: str = Header(default="")):
        from .paper_trial import create
        from .brain import require
        from .price_forecast import ECB, initialize
        with store.transaction(WORKSPACE) as tx:
            initialize(tx)
            require(tx, ECB, ["analysis","storage","model_processing","display"])
            result = tx.command("paper-trial-start",idempotency_key,{},lambda:create(tx))
        return envelope(request,result)

    @app.post("/v1/paper-trial/check", status_code=202, response_model=Envelope, dependencies=[Depends(context)])
    def check_paper_trial(request: Request, background: BackgroundTasks, idempotency_key: str = Header(default="")):
        response=mutate(request,"paper-trial-check",idempotency_key,{},lambda tx:enqueue(tx,"paper_daily",{}))
        background.add_task(drain,settings.database_url,WORKSPACE,response["data"]["id"],storage=settings.storage)
        return response

    @app.post("/v1/prices/refresh", status_code=202, response_model=Envelope, dependencies=[Depends(context)])
    def price_refresh(request: Request, background: BackgroundTasks, idempotency_key: str = Header(default="")):
        from .price_forecast import initialize, ECB
        from .brain import require
        def create(tx):
            initialize(tx)
            require(tx, ECB, ["storage", "analysis", "display"])
            return enqueue(tx, "price_refresh", {"budget": {"max_wall_seconds": 120}})
        response = mutate(request, "price-refresh", idempotency_key, {}, create)
        background.add_task(drain, settings.database_url, WORKSPACE, response["data"]["id"], storage=settings.storage)
        return response

    @app.post("/v1/prices/forecast", response_model=Envelope, dependencies=[Depends(context)])
    def price_forecast(body: PriceForecast, request: Request, idempotency_key: str = Header(default="")):
        from .price_forecast import create_forecast, dataset
        # Recheck current rights even when an idempotency response already exists.
        with store.transaction(WORKSPACE) as tx:
            dataset(tx, body.dataset_id)
            result = tx.command("price-forecast", idempotency_key, body.model_dump(),
                lambda: create_forecast(tx, body.dataset_id, body.horizon, body.one_way_cost_bps))
        return envelope(request, result)

    @app.get("/v1/prices/forecast/{id}", response_model=Envelope, dependencies=[Depends(context)])
    def saved_price_forecast(id: str, request: Request):
        from .strategy_lab import check_rights
        with store.transaction(WORKSPACE) as tx:
            report = tx.get("price_forecast", id)
            check_rights(tx, report["source_id"], model=True, display=True)
            return envelope(request, report)

    @app.get("/v1/strategy/datasets", response_model=Envelope, dependencies=[Depends(context)])
    def strategy_datasets(request: Request):
        with store.transaction(WORKSPACE) as tx:
            return envelope(request,[{k:v for k,v in row.items() if k != "bars"} | {"bar_count":len(row["bars"])}
                for row in tx.list("strategy_dataset") if all(source_allowed(tx,row["source_id"],use) for use in ["analysis","display"])])

    @app.post("/v1/strategy/research", status_code=202, response_model=Envelope, dependencies=[Depends(context)])
    def strategy_research(body: StrategyResearchRequest, request: Request, background: BackgroundTasks, idempotency_key: str = Header(default="")):
        from .strategy_lab import check_rights, fixture_dataset
        def create(tx):
            dataset = tx.get("strategy_dataset",body.dataset_id) if body.dataset_id else fixture_dataset(tx)
            check_rights(tx,dataset["source_id"],model=True)
            return enqueue(tx,"strategy_research",body.model_dump() | {"budget":{"max_wall_seconds":300}})
        response = mutate(request,"strategy-research",idempotency_key,body.model_dump(),create)
        background.add_task(drain,settings.database_url,WORKSPACE,response["data"]["id"])
        return response

    @app.get("/v1/strategy/research", response_model=Envelope, dependencies=[Depends(context)])
    def strategy_results(request: Request):
        with store.transaction(WORKSPACE) as tx:
            return envelope(request,[row for row in tx.list("strategy_research") if all(
                source_allowed(tx,row["source_id"],use) for use in ["analysis","display"])])

    @app.get("/v1/strategy/research/{id}", response_model=Envelope, dependencies=[Depends(context)])
    def strategy_result(id: str, request: Request):
        from .strategy_lab import check_rights
        with store.transaction(WORKSPACE) as tx:
            row = tx.get("strategy_research",id)
            check_rights(tx,row["source_id"],display=True)
            return envelope(request,row)

    @app.get("/v1/integrations", response_model=Envelope, dependencies=[Depends(context)])
    def integrations(request: Request):
        from .integrations import catalogue
        with store.transaction(WORKSPACE) as tx:
            reports = tx.list("integration_report")
        return envelope(request, dict(repositories=catalogue(), reports=reports,
            scope="Offline component exercises; configured end-to-end research is separate"))

    @app.get("/v1/ai/local", response_model=Envelope, dependencies=[Depends(context)])
    def local_ai(request: Request):
        from .local_ai import status
        with store.transaction(WORKSPACE) as tx:
            reports = tx.list("local_model_report")
        return envelope(request, dict(**status(), reports=reports))

    @app.post("/v1/ai/local/exercise", status_code=202, response_model=Envelope, dependencies=[Depends(context)])
    def local_ai_exercise(request: Request, background: BackgroundTasks, idempotency_key: str = Header(default="")):
        response = mutate(request, "local-model-exercise", idempotency_key, {},
            lambda tx: enqueue(tx, "local_model_exercise", {"budget":{"max_wall_seconds":240}}))
        background.add_task(drain, settings.database_url, WORKSPACE, response["data"]["id"])
        return response

    @app.post("/v1/integrations/{id}/exercise", status_code=202, response_model=Envelope, dependencies=[Depends(context)])
    def integration_exercise(id: str, request: Request, background: BackgroundTasks, idempotency_key: str = Header(default="")):
        from .integrations import repository
        repository(id)
        response = mutate(request, "integration:" + id, idempotency_key, {"repository": id},
            lambda tx: enqueue(tx, "integration_component", {"repository": id, "budget": {"max_wall_seconds": 300}}))
        background.add_task(drain, settings.database_url, WORKSPACE, response["data"]["id"])
        return response

    @app.get("/v1/sources/{id}/health", response_model=Envelope, dependencies=[Depends(context)])
    def source_health(id: str, request: Request):
        with store.transaction(WORKSPACE) as tx:
            source = tx.get("source", id)
            return envelope(request, dict(source=source, feed=tx.get("feed_health", id, False)))

    @app.post("/v1/imports", response_model=Envelope, dependencies=[Depends(context)])
    def imports(body: Import, request: Request, idempotency_key: str = Header(default="")):
        return mutate(request, "imports", idempotency_key, body.model_dump(), lambda tx: preview_import(tx, body.records))

    @app.post("/v1/documents", response_model=Envelope, dependencies=[Depends(context)])
    def document(body: Capture, request: Request, idempotency_key: str = Header(default="")):
        from .captures import document_capture
        return mutate(request, "document", idempotency_key, body.model_dump(),
                      lambda tx: document_capture(tx, settings.storage, **body.model_dump()))

    @app.post("/v1/sources/{id}/configure", response_model=Envelope, dependencies=[Depends(context)])
    def configure_source(id: str, body: SourceConfiguration, request: Request, idempotency_key: str = Header(default="")):
        def configure(tx):
            source=tx.get("source",id)
            if source["version"] != body.expected_version:
                raise DomainError("SOURCE_VERSION_CONFLICT", "Reload the source before editing its rights", 409)
            allowed={"storage","analysis","display","model_processing","export","redistribution"}
            if not set(body.permissions) <= allowed:
                raise DomainError("INVALID_PERMISSION", "Unknown source permission")
            source.update(permissions={k:body.permissions.get(k,False) for k in allowed},
                version=source["version"]+1, rights_attestation=body.rights_attestation, dataset_scope=body.dataset_scope,
                status="configured_unverified", configured_at=now())
            tx.put("source",source)
            tx.audit("PermissionChanged",dict(source_id=id,version=source["version"],permissions=source["permissions"]))
            return source
        return mutate(request,"source-config:"+id,idempotency_key,body.model_dump(),configure)

    @app.post("/v1/imports/{id}/commit", response_model=Envelope, dependencies=[Depends(context)])
    def commit(id: str, body: Commit, request: Request, idempotency_key: str = Header(default="")):
        return mutate(request, "commit:" + id, idempotency_key, body.model_dump(),
                      lambda tx: commit_import(tx, id, body.preview_hash, body.accept_quarantine))

    @app.get("/v1/memory", response_model=Envelope, dependencies=[Depends(context)])
    def memory(request: Request, mode: str = "current", as_of: str | None = None,
               logical_key: str | None = None, all_versions: bool = False):
        with store.transaction(WORKSPACE) as tx:
            rows = query_records(tx, mode, as_of, logical_key, all_versions, use="display")
            return envelope(request, rows, mode=mode, as_of=as_of, snapshot_hash=digest([r["record_id"] for r in rows]))

    @app.post("/v1/search", response_model=Envelope, dependencies=[Depends(context)])
    def search_api(body: Search, request: Request):
        with store.transaction(WORKSPACE) as tx:
            return envelope(request, search(tx, body.query, body.temporal.model_dump(), body.limit, body.entity_ids))

    @app.get("/v1/evidence/{id}", response_model=Envelope, dependencies=[Depends(context)])
    def evidence(id: str, request: Request):
        with store.transaction(WORKSPACE) as tx:
            return envelope(request, citation(tx, id))

    @app.post("/v1/investigations", status_code=202, response_model=Envelope, dependencies=[Depends(context)])
    def investigations(body: Investigation, request: Request, background: BackgroundTasks, idempotency_key: str = Header(default="")):
        response = mutate(request, "investigation", idempotency_key, body.model_dump(),
                          lambda tx: enqueue(tx, "investigation", body.model_dump()))
        background.add_task(drain, settings.database_url, WORKSPACE, response["data"]["id"])
        return response

    @app.get("/v1/investigations/{id}", response_model=Envelope, dependencies=[Depends(context)])
    def investigation(id: str, request: Request):
        with store.transaction(WORKSPACE) as tx:
            result = tx.get("investigation", id)
            for dependency in result.get("dependency_ids", []):
                citation(tx, dependency)
            return envelope(request, result)

    @app.post("/v1/experiments", status_code=202, response_model=Envelope, dependencies=[Depends(context)])
    def experiments(body: Experiment, request: Request, background: BackgroundTasks, idempotency_key: str = Header(default="")):
        response = mutate(request, "experiment", idempotency_key, body.model_dump(),
                          lambda tx: enqueue(tx, "experiment", body.model_dump()))
        background.add_task(drain, settings.database_url, WORKSPACE, response["data"]["id"])
        return response

    @app.get("/v1/experiments/{id}", response_model=Envelope, dependencies=[Depends(context)])
    def experiment(id: str, request: Request):
        with store.transaction(WORKSPACE) as tx:
            return envelope(request, tx.get("experiment", id))

    @app.post("/v1/experiments/{id}/forecast", response_model=Envelope, dependencies=[Depends(context)])
    def forecast(id: str, body: Forecast, request: Request, idempotency_key: str = Header(default="")):
        from .research import FEATURES, forecast_candidate
        if set(body.features) != set(FEATURES):
            raise DomainError("MISSING_FEATURE","Supply every required feature from the frozen candidate contract")
        return mutate(request,"forecast:"+id,idempotency_key,body.model_dump(),
            lambda tx:forecast_candidate(tx,id,**body.model_dump()))

    @app.post("/v1/demos/round-trip", status_code=202, response_model=Envelope, dependencies=[Depends(context)])
    def demo(request: Request, background: BackgroundTasks, idempotency_key: str = Header(default="")):
        response = mutate(request, "golden", idempotency_key, {}, lambda tx: enqueue(tx, "golden_round_trip", {}))
        background.add_task(drain, settings.database_url, WORKSPACE, response["data"]["id"])
        return response

    @app.get("/v1/jobs/{id}", response_model=Envelope, dependencies=[Depends(context)])
    def job(id: str, request: Request):
        with store.transaction(WORKSPACE) as tx:
            return envelope(request, tx.get("job", id))

    @app.post("/v1/jobs/{id}/cancel", response_model=Envelope, dependencies=[Depends(context)])
    def cancel_job(id: str, request: Request, idempotency_key: str = Header(default="")):
        def cancel(tx):
            result = tx.get("job", id)
            if result["state"] not in {"succeeded", "failed", "cancelled"}:
                result.update(cancel_requested=True, state="cancelled")
                tx.put("job", result)
                tx.audit("JobCancelled", dict(job_id=id))
            return result
        return mutate(request, "cancel:" + id, idempotency_key, {}, cancel)

    @app.post("/v1/policy/evaluate", response_model=Envelope, dependencies=[Depends(context)])
    def policy(body: Policy, request: Request):
        return envelope(request, score(body.current, body.forecast_bps, body.uncertainty_bps,
                                      body.cost_bps, body.exit_cost_bps, body.margin_bps))

    @app.get("/v1/research/evidence-value", response_model=Envelope, dependencies=[Depends(context)])
    def evidence_policy(request: Request, query_cost: str = "10"):
        return envelope(request, evidence_value(query_cost))

    @app.post("/v1/paper/portfolios", response_model=Envelope, dependencies=[Depends(context)])
    def portfolios(body: Portfolio, request: Request, idempotency_key: str = Header(default="")):
        return mutate(request, "portfolio", idempotency_key, body.model_dump(),
                      lambda tx: account_create(tx, body.name, body.cash))

    @app.post("/v1/market/snapshots", response_model=Envelope, dependencies=[Depends(context)])
    def snapshot(body: Snapshot, request: Request, idempotency_key: str = Header(default="")):
        from .snapshots import freeze
        return mutate(request,"snapshot",idempotency_key,body.model_dump(),lambda tx:freeze(tx,**body.model_dump()))

    @app.post("/v1/paper/decisions", response_model=Envelope, dependencies=[Depends(context)])
    def decision_api(body: Decision, request: Request, idempotency_key: str = Header(default="")):
        def evaluate(tx):
            snapshot=tx.get("snapshot",body.snapshot_id)
            account=tx.get("account",body.account_id)
            if account["mode"] != "fixture" or snapshot["input_mode"] != "fixture":
                raise DomainError("MODE_MISMATCH","This local command is restricted to the fixture account",403)
            proposed=body.model_dump()
            if body.forecast_id:
                prediction=tx.get("forecast",body.forecast_id)
                if prediction["symbol"]!=snapshot["symbol"] or prediction["cutoff"]!=snapshot["cutoff"]:
                    raise DomainError("FORECAST_SCOPE","The forecast and snapshot must have the same instrument and cutoff")
                if D(prediction["forecast_bps"])!=D(body.forecast_bps) or D(prediction["uncertainty_bps"])!=D(body.uncertainty_bps):
                    raise DomainError("FORECAST_CHANGED","Forecast values must match the stored model run")
                proposed["model_version"]=prediction["model_version"]
            return decision(tx,dict(**proposed,symbol=snapshot["symbol"],cutoff=snapshot["cutoff"],input_mode="fixture"))
        return mutate(request,"decision",idempotency_key,body.model_dump(),evaluate)

    @app.post("/v1/paper/dispatch", response_model=Envelope, dependencies=[Depends(context)])
    def dispatch_api(body: Dispatch, request: Request, background: BackgroundTasks, idempotency_key: str = Header(default="")):
        result=mutate(request,"dispatch",idempotency_key,body.model_dump(),lambda tx:reserve_order(tx,**body.model_dump()))
        if result["data"].get("status") == "requested":
            from .brokers import FixtureBroker, process_order
            background.add_task(process_order,store,WORKSPACE,result["data"]["id"],FixtureBroker(store,WORKSPACE))
        return result

    @app.get("/v1/paper/portfolios/{id}", response_model=Envelope, dependencies=[Depends(context)])
    def account(id: str, request: Request):
        with store.transaction(WORKSPACE) as tx:
            return envelope(request, portfolio(tx, id))

    @app.post("/v1/paper/portfolios/{id}/halt", response_model=Envelope, dependencies=[Depends(context)])
    def halt_account(id: str, body: Halt, request: Request, idempotency_key: str = Header(default="")):
        return mutate(request, "halt:" + id, idempotency_key, body.model_dump(), lambda tx: halt(tx, id, body.reason, body.enabled))

    @app.get("/v1/audit", response_model=Envelope, dependencies=[Depends(context)])
    def audit(request: Request, after: int = 0):
        return envelope(request, store.audit(WORKSPACE, after))

    @app.get("/v1/acceptance", response_model=Envelope, dependencies=[Depends(context)])
    def acceptance(request: Request):
        path = ROOT / "var/acceptance.json"
        observed = json.loads(path.read_text()) if path.exists() else {"tests": "not_run"}
        return envelope(request, observed)

    return app

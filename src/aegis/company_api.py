"""Authenticated desk reads and owner operations for the isolated company fixture."""
import secrets
from typing import Literal

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from pydantic import Field

from . import company_fixture as fixture, company_learning as learning, company_memory as memory
from .api import Body, Envelope
from .policy import instant
from .store import DomainError, canonical

Desk = Literal["rates", "credit"]
Mode = Literal["source_as_of", "system_as_of"]
Action = Literal["amend", "revoke_policy", "grant_policy", "remove_policy", "withdraw_training", "grant_training"]


class Sync(Body):
    cursor: int = Field(ge=0)
    limit: int = Field(default=32, ge=1, le=100)


class Change(Body):
    action: Action


class Review(Body):
    cutoff: str = Field(default=fixture.REPLAY_AT, max_length=64)
    mode: Mode = "source_as_of"


def router_for(store, settings):
    router = APIRouter(prefix="/v1/company-memory", tags=["Company memory"])
    with store.transaction(memory.TENANT) as tx:
        memory.initialise(tx)

    def identity(authorization: str = Header(default=""), x_workspace_id: str = Header(default=memory.TENANT)):
        for name, secret in (("owner", settings.token), ("rates", settings.company_rates_token),
                             ("credit", settings.company_credit_token)):
            if secret and secrets.compare_digest(authorization.encode(), ("Bearer " + secret).encode()):
                if x_workspace_id != memory.TENANT:
                    raise DomainError("WORKSPACE_FORBIDDEN", "This identity cannot open that company workspace.", 403)
                return name
        raise DomainError("UNAUTHENTICATED", "A local owner or configured desk credential is required.", 401)

    def operator(who=Depends(identity)):
        if who != "owner":
            raise DomainError("OPERATOR_REQUIRED", "Only the local operator can manage the sample archive.", 403)

    def audience(desk: Desk, who=Depends(identity)):
        if who not in ("owner", desk):
            raise memory.unavailable()
        return desk

    def result(request, data):
        return dict(request_id=request.state.request_id, workspace_id=memory.TENANT, data=data,
                    meta=dict(profile="synthetic_company_replay", specification="4.2"))

    @router.get("/operator", response_model=Envelope, dependencies=[Depends(operator)])
    def inventory(request: Request):
        with store.transaction(memory.TENANT) as tx:
            return result(request, dict(**memory.coverage(tx), amended=bool(tx.get("control", "amendment", False))))

    @router.post("/operator/sync", response_model=Envelope, dependencies=[Depends(operator)])
    def sync(body: Sync, request: Request, idempotency_key: str = Header(default="")):
        with store.transaction(memory.TENANT) as tx:
            receipt = tx.command("sync", idempotency_key, body.model_dump(),
                                 lambda: memory.sync_page(tx, body.cursor, body.limit))
            return result(request, receipt)

    @router.post("/operator/change", response_model=Envelope, dependencies=[Depends(operator)])
    def change(body: Change, request: Request, idempotency_key: str = Header(default="")):
        with store.transaction(memory.TENANT) as tx:
            receipt = tx.command("fixture-change", idempotency_key, body.model_dump(),
                                 lambda: memory.change_fixture(tx, body.action))
            return result(request, receipt)

    @router.get("/desks/{desk}/review", response_model=Envelope)
    def review(request: Request, desk: Desk = Depends(audience), mode: Mode = "source_as_of",
               cutoff: str = Query(default=fixture.REPLAY_AT, max_length=64)):
        with store.transaction(memory.TENANT) as tx:
            return result(request, memory.desk_review(tx, desk, instant(cutoff), mode))

    @router.get("/desks/{desk}/search", response_model=Envelope)
    def search(request: Request, desk: Desk = Depends(audience), q: str = Query(default="", max_length=200),
               mode: Mode = "source_as_of", cutoff: str = Query(default=fixture.REPLAY_AT, max_length=64)):
        with store.transaction(memory.TENANT) as tx:
            return result(request, memory.search(tx, desk, q, instant(cutoff), mode))

    @router.post("/desks/{desk}/model-check", response_model=Envelope)
    def model_check(body: Review, request: Request, desk: Desk = Depends(audience)):
        from .company_model import check
        return result(request, check(store, desk, instant(body.cutoff), body.mode))

    @router.get("/desks/{desk}/evidence/{key}", response_model=Envelope)
    def evidence(key: str, request: Request, desk: Desk = Depends(audience), mode: Mode = "source_as_of",
                 cutoff: str = Query(default=fixture.REPLAY_AT, max_length=64)):
        with store.transaction(memory.TENANT) as tx:
            return result(request, memory.evidence(tx, desk, key, instant(cutoff), mode))

    @router.get("/desks/{desk}/reports", response_model=Envelope)
    def reports(request: Request, desk: Desk = Depends(audience)):
        with store.transaction(memory.TENANT) as tx:
            items = []
            index = tx.get("report_list", desk, False) or {"reports": []}
            for key in reversed(index["reports"]):
                try:
                    report = memory.read_report(tx, desk, key)
                except DomainError as error:
                    if error.code != "UNAVAILABLE":
                        raise
                    continue
                items.append(dict(id=key, cutoff=report["cutoff"], mode=report["mode"]))
            return result(request, items)

    @router.post("/desks/{desk}/reports", response_model=Envelope)
    def save(body: Review, request: Request, desk: Desk = Depends(audience)):
        with store.transaction(memory.TENANT) as tx:
            receipt = memory.save_review(tx, desk, instant(body.cutoff), body.mode)
            index = tx.get("report_list", desk, False) or {"id": desk, "reports": []}
            if receipt["id"] not in index["reports"]:
                index["reports"].append(receipt["id"])
                tx.put("report_list", index)
            return result(request, receipt)

    @router.get("/desks/{desk}/reports/{key}", response_model=Envelope)
    def saved(key: str, request: Request, desk: Desk = Depends(audience)):
        with store.transaction(memory.TENANT) as tx:
            return result(request, memory.read_report(tx, desk, key))

    @router.get("/desks/{desk}/reports/{key}/export")
    def export(key: str, desk: Desk = Depends(audience)):
        with store.transaction(memory.TENANT) as tx:
            report = memory.read_report(tx, desk, key, "export")
            return Response(canonical(report), media_type="application/json",
                            headers={"Content-Disposition": f'attachment; filename="{desk}-review-{key[:12]}.json"'})

    @router.post("/desks/{desk}/studies", response_model=Envelope)
    def run_study(request: Request, desk: Desk = Depends(audience)):
        with store.transaction(memory.TENANT) as tx:
            return result(request, learning.evaluate(tx, desk))

    @router.get("/desks/{desk}/studies", response_model=Envelope)
    def latest_study(request: Request, desk: Desk = Depends(audience)):
        with store.transaction(memory.TENANT) as tx:
            pointer = tx.get("latest_study", desk, False)
            if pointer:
                try:
                    return result(request, {"latest": learning.read_study(tx, desk, pointer["study_id"])})
                except DomainError as error:
                    if error.code != "UNAVAILABLE":
                        raise
            return result(request, {"latest": None})

    @router.get("/desks/{desk}/studies/{key}", response_model=Envelope)
    def study(key: str, request: Request, desk: Desk = Depends(audience)):
        with store.transaction(memory.TENANT) as tx:
            return result(request, learning.read_study(tx, desk, key))

    return router

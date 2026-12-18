"""Persistent public macro memory, bounded refresh scheduling and evaluated experience memory."""
import asyncio
from datetime import date, timedelta
import json
from uuid import NAMESPACE_URL, uuid4, uuid5

import httpx

from .captures import document_capture
from .memory import commit_import, preview_import, query_records, source_allowed
from .policy import D, instant
from .store import DomainError, Store, digest, now

TREASURY = str(uuid5(NAMESPACE_URL,"https://fiscaldata.treasury.gov/aegis/debt-to-penny"))
ENDPOINT = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/debt_to_penny"
LICENCE = "https://fiscaldata.treasury.gov/api-documentation/"
INTERVAL = 3600


def initialize(tx):
    if not tx.get("source",TREASURY,False):
        tx.put("source",dict(id=TREASURY,source_id=TREASURY,slug="treasury_fiscal_data",description="US Treasury Debt to the Penny · public macro data",
            version=1,status="configured_not_observed",transport="poll",documentation_url=LICENCE,
            permissions={k:True for k in ["storage","analysis","display","model_processing","export","redistribution"]},
            permission_status="publisher_open_commercial_reuse",rights_attestation="Treasury Fiscal Data API License and Authorization: free copying, adaptation and commercial/non-commercial reuse.",
            rights_reference=LICENCE,rights_checked_at="2026-12-05",dataset_scope="Debt to the Penny: record_date and total public debt outstanding; no third-party data",
            settings=dict(poll_interval_seconds=INTERVAL,rows_per_capture=1000,release_cadence="Business-day macro release; not a market tick feed"),
            activation_requirements=[],secret_environment_variables=[]))


def require(tx, source_id, uses):
    if not all(source_allowed(tx,source_id,use) for use in uses):
        raise DomainError("SOURCE_RIGHTS","Current source permissions do not cover this operation",403)


def fetch_treasury():
    # Fixed public host/path; no user-controlled URL, cookies, keys, proxy or redirects.
    with httpx.Client(trust_env=False,follow_redirects=False,timeout=30) as client:
        with client.stream("GET",ENDPOINT,params={"fields":"record_date,tot_pub_debt_out_amt","sort":"-record_date","page[size]":"1000","format":"json"},
                           headers={"User-Agent":"AEGIS-Research/0.1 (bounded public macro ingestion)"}) as response:
            response.raise_for_status()
            raw=bytearray()
            for chunk in response.iter_bytes():
                raw.extend(chunk)
                if len(raw)>2_000_000:
                    raise DomainError("SOURCE_RESPONSE_SIZE","Treasury response exceeds the capture limit")
    return bytes(raw).decode("utf-8")


def ingest_treasury(store,workspace,storage,fetch=None,job_id=None,fence=None):
    with store.transaction(workspace) as tx:
        initialize(tx)
        require(tx,TREASURY,["storage","analysis"])
    raw=(fetch or fetch_treasury)()
    received=now()
    try:
        payload=json.loads(raw)
        rows=payload["data"]
        if not isinstance(rows,list) or not 1 <= len(rows) <= 1000: raise ValueError()
        points={}
        for row in rows:
            day=date.fromisoformat(row["record_date"])
            amount=D(row["tot_pub_debt_out_amt"])
            if day>instant(received).date() or amount<0: raise ValueError()
            value=format(amount,"f")
            if day.isoformat() in points and points[day.isoformat()] != value: raise ValueError()
            points[day.isoformat()]=value
    except (KeyError,TypeError,ValueError):
        raise DomainError("INVALID_SOURCE_PAYLOAD","Treasury dates and debt values did not match the source contract") from None
    snapshot=digest(points)
    with store.transaction(workspace) as tx:
        if job_id:
            job=tx.get("job",job_id)
            if job["fence"] != fence: raise DomainError("JOB_LEASE_LOST","Ingestion worker lease changed")
            if job["cancel_requested"]: return dict(state="cancelled")
        require(tx,TREASURY,["storage","analysis"])
        source=tx.get("source",TREASURY)
        current={r["logical_key"]:r for r in tx.list("record") if r["source_id"]==TREASURY and r["record_type"]=="financial_fact"}
        changes=[(day,value) for day,value in sorted(points.items()) if current.get("treasury/total-public-debt/USD/"+day,{}).get("value") != value]
        if changes:
            document=document_capture(tx,storage,source_id=TREASURY,title="US Treasury Debt to the Penny · captured source response",
                content=raw,source_available_at=received,availability_precision="upper_bound",availability_basis="capture_time",
                evidence_class="observed",data_mode="historical",source_url=ENDPOINT)
            # The document is the original source response; each derived fact cites its exact stored capture.
            facts=[]
            for day,value in changes:
                key="treasury/total-public-debt/USD/"+day
                prior=current.get(key)
                id=str(uuid4())
                fact=dict(schema_version="1.0",record_type="financial_fact",record_id=id,workspace_id=workspace,source_id=TREASURY,
                    entitlement_id=str(uuid5(NAMESPACE_URL,LICENCE)),logical_key=key,source_available_at=received,
                    availability_precision="upper_bound",availability_basis="capture_time",received_at=received,stored_at=now(),
                    revision_of=prior["record_id"] if prior else None,provenance_ids=[document["id"]],evidence_class="observed",data_mode="historical",
                    entity_id=str(uuid5(NAMESPACE_URL,"https://home.treasury.gov")),metric="total_public_debt_outstanding",value=value,unit="USD",
                    period_start=day,period_end=day,accounting_basis="US Treasury Debt to the Penny outstanding balance",
                    dimensions={"observation_date":day,"publication_time":"Unknown; capture provides an availability upper bound"},evidence_ids=[document["id"]])
                facts.append(fact)
            preview=preview_import(tx,facts)
            if preview["quarantine"]: raise DomainError("SOURCE_NORMALIZATION","Treasury facts failed canonical validation")
            commit_import(tx,preview["id"],preview["preview_hash"])
        source.update(status="ready",last_sync_at=received,latest_observation_date=max(points),last_snapshot_hash=snapshot)
        tx.put("source",source)
        result=tx.put("brain_ingestion",dict(id=str(uuid4()),source_id=TREASURY,created_at=received,state="succeeded",snapshot_hash=snapshot,
            observations_seen=len(points),new_versions=len(changes),latest_observation_date=max(points),original_publication_time="unknown",
            feed_kind="polled_macro_release_not_trade_quotes"),immutable=True)
        tx.audit("BrainSourceRefreshed",dict(ingestion_id=result["id"],source_id=TREASURY,new_versions=len(changes),snapshot_hash=snapshot))
        return result


def learn_research(tx,report):
    """Record measured experiment outcomes, not invented causal rules or model-weight changes."""
    id="strategy:"+report["id"]
    if tx.get("experience",id,False): return tx.get("experience",id)
    evaluation=report["evaluation"]
    outcome=dict(id=id,kind="strategy_experiment",research_id=report["id"],source_id=report["source_id"],created_at=now(),
        data_mode=report["data_mode"],data_hash=report["data_hash"],design_hash=report["design_hash"],
        verdict=evaluation["verdict"],reasons=evaluation["rejection_reasons"],holdout_end=evaluation["windows"]["holdout_end"],
        holdout_return_percent=evaluation["holdout"]["net_return_percent"] if evaluation["holdout"] else None,
        lesson_scope="This experiment only; no general market law or profitability inferred",model_updated=False,
        historical_feature_eligibility="Not eligible before this experience was actually recorded")
    tx.put("experience",outcome,immutable=True)
    tx.audit("ResearchExperienceRecorded",dict(experience_id=id,research_id=report["id"],verdict=outcome["verdict"]))
    return outcome


def checkpoint_experiences(tx):
    added=0
    for report in tx.list("strategy_research"):
        if source_allowed(tx,report["source_id"],"analysis") and not tx.get("experience","strategy:"+report["id"],False):
            learn_research(tx,report)
            added+=1
    return added


def memory_snapshot(tx,limit=8):
    facts=[r for r in query_records(tx) if r["record_type"]=="financial_fact" and source_allowed(tx,r["source_id"],"model_processing")]
    facts.sort(key=lambda r:(r.get("data_mode")=="synthetic", -date.fromisoformat(r["period_end"]).toordinal(),r["record_id"]))
    selected=[]
    for record in facts:
        dependencies=[tx.get("record",id) for id in record.get("evidence_ids",[])]
        if all(source_allowed(tx,d["source_id"],"analysis") and source_allowed(tx,d["source_id"],"model_processing") and source_allowed(tx,d["source_id"],"display") for d in dependencies):
            selected.append(dict(id=record["record_id"],metric=record["metric"],value=record["value"],unit=record["unit"],period_end=record["period_end"],
                source_id=record["source_id"],entity_id=record["entity_id"],data_mode=record["data_mode"],source_available_at=record["source_available_at"],
                availability_precision=record["availability_precision"],received_at=record["received_at"],evidence_ids=record["evidence_ids"]))
        if len(selected)>=limit: break
    return selected


def brief_dependencies(tx,brief):
    for id in brief["dependency_ids"]:
        record=tx.get("record",id)
        require(tx,record["source_id"],["analysis","display"])


def verified_observations(facts):
    groups={}
    for fact in facts:
        groups.setdefault((fact["source_id"],fact.get("entity_id"),fact["metric"],fact["unit"]),[]).append(fact)
    observations=[]
    for (_,entity,metric,unit),group in groups.items():
        group.sort(key=lambda r:(r["period_end"],r["id"]))
        if len({f["period_end"] for f in group})!=len(group):continue
        first,last=group[0],group[-1]
        lowest=min(group,key=lambda r:D(r["value"]));highest=max(group,key=lambda r:D(r["value"]))
        moves=[D(group[i]["value"])-D(group[i-1]["value"]) for i in range(1,len(group))]
        direction="mixed_increases_and_decreases" if any(v>0 for v in moves) and any(v<0 for v in moves) else "nondecreasing" if any(v>0 for v in moves) else "nonincreasing" if any(v<0 for v in moves) else "unchanged_or_single_observation"
        observations.append(dict(metric=metric,entity_id=entity,unit=unit,earliest_date=first["period_end"],latest_date=last["period_end"],latest_value=last["value"],
            minimum_value=lowest["value"],minimum_date=lowest["period_end"],maximum_value=highest["value"],maximum_date=highest["period_end"],
            net_change=str(D(last["value"])-D(first["value"])),direction=direction,observation_count=len(group),input_ids=[f["id"] for f in group],
            method="Exact decimal comparisons and last-minus-first calculation over this frozen sample; not a causal or market forecast"))
    return observations


def brief_view(brief):
    return dict(brief,verified_observations=verified_observations(brief["facts"]),
        interpretation_gate="Unreviewed model prose; not accepted as a verified financial fact or trading input")


def run_brief(store,workspace,question):
    from .local_ai import brain_interpret
    with store.transaction(workspace) as tx:
        facts=memory_snapshot(tx)
        if not facts: raise DomainError("NO_KNOWLEDGE","No eligible model-permitted financial facts are stored")
        dependencies=sorted({id for f in facts for id in [f["id"],*f["evidence_ids"]]})
    interpretation,model=brain_interpret(question,facts)
    allowed={f["id"] for f in facts}
    if any(not item["evidence_ids"] or not set(item["evidence_ids"]) <= allowed for item in interpretation["interpretations"]):
        raise DomainError("INVALID_MODEL_CITATIONS","Brain interpretation referenced evidence outside the frozen snapshot")
    report=dict(id=str(uuid4()),created_at=now(),question=question,facts=facts,interpretation=interpretation,model=model,
        dependency_ids=dependencies,snapshot_hash=digest(facts),review_status="unreviewed_interpretation",execution="no_order_tools",
        coverage="Stored macro/evidence snapshot only; not a comprehensive market forecast")
    with store.transaction(workspace) as tx:
        for id in dependencies:
            record=tx.get("record",id)
            require(tx,record["source_id"],["analysis","display","model_processing"])
    return brief_view(report)


def overview(tx,enabled=False):
    initialize(tx)
    records=[r for r in tx.list("record") if source_allowed(tx,r["source_id"],"display") and source_allowed(tx,r["source_id"],"analysis")]
    experiences=[e for e in tx.list("experience") if source_allowed(tx,e["source_id"],"analysis") and source_allowed(tx,e["source_id"],"display")]
    briefs=[]
    for b in tx.list("brain_brief"):
        try: brief_dependencies(tx,b)
        except DomainError: continue
        briefs.append(brief_view(b))
    return dict(records=len(records),observed_versions=sum(r["evidence_class"]=="observed" for r in records),
        revisions=sum(bool(r.get("revision_of")) for r in records),experiences=experiences,briefs=briefs[-10:],facts=memory_snapshot(tx),
        source=tx.get("source",TREASURY),polling=dict(runtime_enabled=enabled,**(tx.get("setting","brain-policy",False) or dict(enabled=True))),
        learning_evaluations=[{k:v for k,v in r.items() if k!="source_record_ids"} for r in tx.list("learning_evaluation") if source_allowed(tx,r["source_id"],"analysis") and source_allowed(tx,r["source_id"],"display")][-10:],
        ingestions=tx.list("brain_ingestion")[-10:],learning_mode="Evidence/experience memory and experimental macro challengers; foundation-model weights unchanged; no trading promotion")


def schedule_once(settings):
    from .config import WORKSPACE
    from .jobs import drain,enqueue
    store=Store(settings.database_url)
    try:
        with store.transaction(WORKSPACE) as tx:
            initialize(tx)
            policy=tx.get("setting","brain-policy",False) or dict(id="brain-policy",enabled=True)
            if not policy["enabled"] or not all(source_allowed(tx,TREASURY,u) for u in ["storage","analysis"]): return
            active=[j for j in tx.list("job") if j["kind"]=="brain_ingest" and j["state"] in {"queued","running"}]
            if active:
                job=active[0]
            elif policy.get("next_poll_at") and instant(policy["next_poll_at"])>instant(now()): return
            else:
                job=enqueue(tx,"brain_ingest",{})
                policy["next_poll_at"]=(instant(now())+timedelta(seconds=INTERVAL)).isoformat()
                tx.put("setting",policy)
        drain(settings.database_url,WORKSPACE,job["id"],storage=settings.storage)
    finally: store.close()


async def poll_loop(settings):
    while True:
        try: await asyncio.to_thread(schedule_once,settings)
        except Exception:
            # An ingestion failure is retained by the durable job worker; do not kill the API.
            pass
        await asyncio.sleep(60)

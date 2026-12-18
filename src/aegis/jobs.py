"""Database-backed worker with resumable checkpoints and fenced leases."""
from datetime import timedelta
from uuid import uuid4

from .fixtures import golden_step, synthetic_training_rows
from .policy import instant
from .research import investigate, train_trial
from .store import DomainError, Store, now


def enqueue(tx, kind, payload):
    row = tx.put("job", dict(id=str(uuid4()), kind=kind, payload=payload, state="queued", progress=0,
        attempts=0, fence=0, checkpoint=0, cancel_requested=False, created_at=now(),
        max_seconds=min(300, max(1, payload.get("budget", {}).get("max_wall_seconds", 120)))))
    tx.audit("JobQueued", dict(job_id=row["id"], kind=kind))
    return row


def tick(store, workspace, only=None, storage=None):
    with store.transaction(workspace) as tx:
        candidates = [j for j in tx.list("job") if j["state"] in {"queued", "running", "retry_wait"}
            and (not only or j["id"] == only)
            and (not j.get("lease_until") or instant(j["lease_until"]) <= instant(now()))]
        if not candidates:
            return None
        job = candidates[0]
        if job["cancel_requested"]:
            job.update(state="cancelled", finished_at=now())
            return tx.put("job", job)
        job.update(state="running", attempts=job["attempts"] + 1, fence=job["fence"] + 1,
            lease_until=(instant(now()) + timedelta(seconds=job["max_seconds"] + 10)).isoformat())
        fence = job["fence"]
        tx.put("job", job)
    try:
        if job["kind"] == "golden_round_trip":
            golden_step(store, workspace, job["id"])
            with store.transaction(workspace) as tx:
                updated = tx.get("job", job["id"])
                updated["lease_until"] = None
                tx.put("job", updated)
                return updated
        if job["kind"] == "investigation":
            with store.transaction(workspace) as tx:
                if tx.get("job", job["id"])["fence"] != fence:
                    return None
                result = investigate(tx, job["payload"])
                job.update(state="succeeded", progress=100, result_id=result["id"], finished_at=now(), lease_until=None)
                tx.put("job", job)
                return job
        if job["kind"] == "experiment":
            fixture = job["payload"].get("fixture", False)
            rows = synthetic_training_rows() if fixture else job["payload"]["rows"]
            result = train_trial(rows, job["payload"].get("name", "Earnings research"), "synthetic" if fixture else "imported")
            with store.transaction(workspace) as tx:
                current = tx.get("job", job["id"])
                if current["fence"] != fence:
                    return None
                if current["cancel_requested"]:
                    job.update(state="cancelled", lease_until=None)
                else:
                    tx.put("experiment", result, immutable=True)
                    job.update(state="succeeded", progress=100, result_id=result["id"], finished_at=now(), lease_until=None)
                    tx.audit("ExperimentCompleted", dict(experiment_id=result["id"], data_mode=result["data_mode"]))
                tx.put("job", job)
                return job
        if job["kind"] == "integration_component":
            from .integrations import exercise
            result = exercise(job["payload"]["repository"])
            with store.transaction(workspace) as tx:
                current = tx.get("job", job["id"])
                if current["fence"] != fence:
                    return None
                if current["cancel_requested"]:
                    current.update(state="cancelled", lease_until=None)
                else:
                    tx.put("integration_report", result, immutable=True)
                    current.update(state="succeeded" if result["state"] == "component_verified" else "failed",
                                   progress=100, result_id=result["id"], finished_at=now(), lease_until=None)
                    tx.audit("IntegrationComponentExercised", dict(repository=result["repository"],
                        report_id=result["id"], state=result["state"], revision=result["revision"]))
                tx.put("job", current)
                return current
        if job["kind"] == "local_model_exercise":
            from .local_ai import exercise
            result = exercise()
            with store.transaction(workspace) as tx:
                current = tx.get("job", job["id"])
                if current["fence"] != fence:
                    return None
                if current["cancel_requested"]:
                    current.update(state="cancelled", lease_until=None)
                else:
                    tx.put("local_model_report", result, immutable=True)
                    current.update(state="succeeded", progress=100, result_id=result["id"], finished_at=now(), lease_until=None)
                    tx.audit("LocalModelExercised", dict(report_id=result["id"], model_digest=result["model_digest"]))
                tx.put("job", current)
                return current
        if job["kind"] == "strategy_research":
            from .strategy_lab import check_rights, fixture_dataset, run_research
            with store.transaction(workspace) as tx:
                dataset = tx.get("strategy_dataset", job["payload"]["dataset_id"]) if job["payload"].get("dataset_id") else fixture_dataset(tx)
                check_rights(tx,dataset["source_id"],model=True)
                current = tx.get("job", job["id"])
                current.update(progress=10, checkpoint=1)
                tx.put("job",current)
            result = run_research(dataset, job["payload"])
            with store.transaction(workspace) as tx:
                current = tx.get("job", job["id"])
                if current["fence"] != fence:
                    return None
                check_rights(tx,dataset["source_id"],model=True)
                if current["cancel_requested"]:
                    current.update(state="cancelled", lease_until=None)
                else:
                    tx.put("strategy_research", result, immutable=True)
                    from .brain import learn_research
                    learn_research(tx,result)
                    current.update(state="succeeded", progress=100, result_id=result["id"], finished_at=now(), lease_until=None)
                    tx.audit("StrategyResearchCompleted",dict(research_id=result["id"],design_hash=result["design_hash"],
                        data_hash=result["data_hash"],model_digest=result["model"]["digest"],promotion="not_approved"))
                tx.put("job",current)
                return current
        if job["kind"] == "paper_daily":
            from .paper_trial import run_due
            from .config import Settings
            from pathlib import Path
            result=run_due(Settings(store.engine.url.render_as_string(hide_password=False),
                storage or Path(store.engine.url.database).parent,"worker-internal"),job_id=job["id"],fence=fence)
            with store.transaction(workspace) as tx:
                current=tx.get("job",job["id"])
                if current["fence"]!=fence:return None
                current.update(state="cancelled" if result["status"]=="cancelled" else "succeeded",progress=100,result_id=None,summary=result,finished_at=now(),lease_until=None)
                tx.put("job",current)
                return current
        if job["kind"] == "price_refresh":
            from pathlib import Path
            from .price_forecast import refresh
            result = refresh(store, workspace, storage or Path(store.engine.url.database).parent, job_id=job["id"], fence=fence)
            with store.transaction(workspace) as tx:
                current = tx.get("job", job["id"])
                if current["fence"] != fence: return None
                current.update(state="cancelled" if result.get("cancelled") else "succeeded", progress=100,
                    result_id=result.get("id"), finished_at=now(), lease_until=None)
                tx.put("job", current)
                return current
        if job["kind"] == "brain_ingest":
            from pathlib import Path
            from .brain import ingest_treasury
            from .config import Settings
            root=storage or (Path(store.engine.url.database).parent if store.engine.dialect.name=="sqlite" else Settings.load().storage)
            result=ingest_treasury(store,workspace,root,job_id=job["id"],fence=fence)
            with store.transaction(workspace) as tx:
                from .brain import TREASURY
                from .memory import source_allowed
                may_learn=source_allowed(tx,TREASURY,"model_processing")
            if result["state"]!="cancelled" and result["observations_seen"]>=120 and may_learn:
                from .learning import learn_macro
                # New snapshots create a challenger; unchanged snapshots reuse the frozen evaluation.
                learn_macro(store,workspace)
            with store.transaction(workspace) as tx:
                current=tx.get("job",job["id"])
                if current["fence"]!=fence: return None
                current.update(state="cancelled" if result["state"]=="cancelled" else "succeeded",progress=100,
                    result_id=result.get("id"),finished_at=now(),lease_until=None)
                tx.put("job",current)
                return current
        if job["kind"] == "brain_learn":
            from .learning import learn_macro
            result=learn_macro(store,workspace)
            with store.transaction(workspace) as tx:
                current=tx.get("job",job["id"])
                if current["fence"]!=fence:return None
                current.update(state="cancelled" if current["cancel_requested"] else "succeeded",progress=100,
                    result_id=result["id"],finished_at=now(),lease_until=None)
                tx.put("job",current)
                return current
        if job["kind"] == "brain_brief":
            from .brain import run_brief,require
            result=run_brief(store,workspace,job["payload"]["question"])
            with store.transaction(workspace) as tx:
                current=tx.get("job",job["id"])
                if current["fence"]!=fence: return None
                if current["cancel_requested"]:
                    current.update(state="cancelled",lease_until=None)
                else:
                    for id in result["dependency_ids"]:
                        require(tx,tx.get("record",id)["source_id"],["storage","analysis","model_processing","display"])
                    tx.put("brain_brief",result,immutable=True)
                    tx.audit("BrainBriefCreated",dict(brief_id=result["id"],snapshot_hash=result["snapshot_hash"]))
                    current.update(state="succeeded",progress=100,result_id=result["id"],finished_at=now(),lease_until=None)
                tx.put("job",current)
                return current
        raise DomainError("UNKNOWN_JOB", "The worker does not support this job type")
    except Exception as error:
        with store.transaction(workspace) as tx:
            current = tx.get("job", job["id"])
            if current["fence"] == fence:
                current.update(state="failed", lease_until=None, finished_at=now(),
                    error=dict(reason=getattr(error, "code", "WORKER_FAILED"),
                               detail=getattr(error, "detail", "Worker failed; inspect the local diagnostic log")))
                tx.put("job", current)
                tx.audit("JobFailed", dict(job_id=job["id"], reason=current["error"]["reason"]))
        raise


def drain(url, workspace, job_id=None, storage=None):
    for _ in range(10):
        # A new worker DB connection for each checkpoint exercises persistence, not an in-memory replay.
        store = Store(url)
        try:
            try:
                result = tick(store, workspace, job_id, storage=storage)
            except Exception:
                # Failure has already been durably recorded. A background failure must not
                # replace the accepted job response with an unrelated transport exception.
                with store.transaction(workspace) as tx:
                    return tx.get("job",job_id) if job_id else None
            if not result or result["state"] in {"succeeded", "failed", "cancelled"}:
                return result
        finally:
            store.close()

"""Chronological cost-forecast comparison for reviewed synthetic desk examples."""
from fractions import Fraction

from . import company_fixture as fixture
from .company_memory import eligible, permitted, unavailable
from .policy import instant
from .store import DomainError, digest


def fit(rows):
    x = [Fraction(r["body"]["shock_bp"]) for r in rows]
    y = [Fraction(r["body"]["realised_cost_bp"]) for r in rows]
    if len(set(x)) < 2:
        raise DomainError("FIT_COVERAGE", "At least two distinct eligible historical shocks are required.", 409)
    mx, my = sum(x) / len(x), sum(y) / len(y)
    slope = sum((a - mx) * (b - my) for a, b in zip(x, y)) / sum((a - mx) ** 2 for a in x)
    return slope, my - slope * mx


def comparison(rows, holdout):
    slope, intercept = fit(rows)
    errors = [abs(slope * Fraction(r["body"]["shock_bp"]) + intercept -
                  Fraction(r["body"]["realised_cost_bp"])) for r in holdout]
    return dict(count=len(rows), slope=str(slope), intercept=str(intercept),
                mae_bp=round(float(sum(errors) / len(errors)), 6))


def evaluate(tx, desk):
    if desk != "rates":
        raise unavailable()
    state = tx.get("control", "archive")
    if state["cursor"] < state["watermark"]:
        raise DomainError("BACKFILL_PENDING", "Sync the historical archive before fitting a challenger.", 409)
    grants, samples = {}, []
    cutoff = instant(fixture.EVALUATION_AT)
    for key in ("history", "outcomes"):
        source = tx.get("collection", key)
        if permitted(source, desk, "train"):
            grants[key] = source["revision"]
            samples.extend(eligible(tx, source, desk, cutoff, "source_as_of", "train"))
    clean = sorted((r for r in samples if instant(r["body"]["feature_at"]) <= instant(r["body"]["decision_at"])
                    < instant(r["body"]["label_at"]) <= cutoff), key=lambda r: r["body"]["decision_at"])
    prior, refit = instant(fixture.BASE_FIT_AT), instant(fixture.CHALLENGER_FIT_AT)

    def matured(at):
        return [r for r in clean if max(instant(r["body"]["label_at"]), instant(r["available_at"])) <= at]

    baseline, challenger = matured(prior), matured(refit)
    holdout = [r for r in clean if instant(r["body"]["decision_at"]) > refit and r["source"] == "history"]
    if not holdout:
        raise DomainError("HOLDOUT_COVERAGE", "A later eligible holdout is required.", 409)

    def lineage(rows):
        return [dict(version_id=r["id"], sha256=r["sha256"], source=r["source"],
                     decision_at=r["body"]["decision_at"], feature_at=r["body"]["feature_at"],
                     label_at=r["body"]["label_at"]) for r in rows]

    manifest = dict(desk=desk, purpose="synthetic_cost_forecast", rights_versions=grants,
                    base_cutoff=fixture.BASE_FIT_AT, refit_cutoff=fixture.CHALLENGER_FIT_AT,
                    evaluation_cutoff=fixture.EVALUATION_AT, baseline=lineage(baseline),
                    challenger=lineage(challenger), holdout=lineage(holdout), algorithm="linear-cost-ols-v1")
    key = digest(manifest)
    result = dict(id=key, desk=desk, synthetic=True, manifest=manifest, holdout_count=len(holdout),
                  baseline=comparison(baseline, holdout), challenger=comparison(challenger, holdout),
                  promotion="research_only", target="Realised execution cost in basis points")
    if not tx.get("study", key, False):
        tx.put("study", result, immutable=True)
        tx.audit("CompanyChallengerEvaluated", dict(id=key, desk=desk))
    tx.put("latest_study", dict(id=desk, study_id=key))
    return result


def read_study(tx, desk, key):
    result = tx.get("study", key, False)
    if not result or result["desk"] != desk:
        raise unavailable()
    for source_id, revision in result["manifest"]["rights_versions"].items():
        source = tx.get("collection", source_id)
        if not permitted(source, desk, "train") or source["revision"] != revision:
            raise unavailable()
    return result

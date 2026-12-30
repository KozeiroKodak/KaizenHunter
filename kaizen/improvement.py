"""Evidence-first continuous improvement assessment.

A measured benefit is never an authorization to release. The function
evaluates numerical claims; provenance remains a separate quality gate.
"""
import json
import math
from decimal import Decimal, InvalidOperation


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError("not a number")
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("not a number") from exc
    if not result.is_finite():
        raise ValueError("nonfinite")
    return result


def assess(proposal):
    """Return an assessment, never an approval.

    Expected fields: id, hypothesis, baseline, candidate, direction, evidence,
    guardrails. Each guardrail has baseline, candidate, direction, and name.
    Regressed guardrails veto an otherwise positive change.
    """
    errors = []
    if not isinstance(proposal, dict):
        return {"status": "BLOCK", "errors": ["proposal:not-object"]}
    for field in ("id", "hypothesis"):
        if not isinstance(proposal.get(field), str) or not proposal[field].strip():
            errors.append("missing:" + field)
    evidence = proposal.get("evidence")
    if not isinstance(evidence, list) or not evidence or not all(isinstance(p, str) and p.strip() for p in evidence):
        errors.append("evidence:missing")
    guardrails = proposal.get("guardrails")
    if not isinstance(guardrails, list) or not guardrails:
        errors.append("guardrails:missing")
        guardrails = []
    if len(guardrails) > 100:
        errors.append("guardrails:too-many")
        guardrails = guardrails[:100]
    comparisons = []
    for name, metric in [("primary", proposal)] + [(f"guardrail:{i}", item) for i, item in enumerate(guardrails)]:
        if not isinstance(metric, dict):
            errors.append(name + ":not-object")
            continue
        direction = metric.get("direction")
        if direction not in ("lower", "higher"):
            errors.append(name + ":direction-invalid")
            continue
        if name != "primary" and (not isinstance(metric.get("name"), str) or not metric["name"].strip()):
            errors.append(name + ":name-missing")
        try:
            before, after = _number(metric.get("baseline")), _number(metric.get("candidate"))
        except ValueError:
            errors.append(name + ":metric-invalid")
            continue
        delta = (after - before) if direction == "higher" else (before - after)
        comparisons.append({"metric": name, "delta": str(delta), "result": "improved" if delta > 0 else "unchanged" if delta == 0 else "regressed"})
    if errors:
        return {"status": "BLOCK", "errors": sorted(set(errors))}
    primary = comparisons[0]["result"]
    regressed = any(x["result"] == "regressed" for x in comparisons[1:])
    status = "BLOCK_REGRESSION" if regressed or primary == "regressed" else "ELIGIBLE_FOR_REVIEW" if primary == "improved" else "NO_IMPROVEMENT"
    return {"status": status, "errors": [], "metrics": comparisons, "release_approved": False}


def main(argv=None):
    import argparse
    import pathlib
    parser = argparse.ArgumentParser(description="Assess measured Kaizen improvement; never auto-approve release")
    parser.add_argument("proposal", type=pathlib.Path)
    args = parser.parse_args(argv)
    try:
        result = assess(json.loads(args.proposal.read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        result = {"status": "BLOCK", "errors": [str(exc)]}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["status"] == "ELIGIBLE_FOR_REVIEW" else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Recompute E2M's published records; this does not execute candidate programs.

Run from the repository root:
    python -m research.aes_e2m.analyze_published --output results/aes-e2m/published.json

Only the Python standard library is required. Missing counts stay unknown;
malformed, duplicated, or inconsistent records fail rather than being dropped.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
from typing import Any

UPSTREAM_COMMIT = "e41b43e602b21331789afb9b8ed19a7d1f6fe3ce"
SOURCE_PATHS = {
    "audit": "results/round7/audit.json",
    "recheck": "results/round7/recheck.json",
    "training": "results/runs/qlora7b-v2/summary.json",
}


class DataError(ValueError):
    """A source record cannot support the requested analysis."""


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise DataError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def _nonfinite(value: str) -> None:
    raise DataError(f"non-finite JSON number: {value}")


def load_json(raw: bytes) -> dict[str, Any]:
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object, parse_constant=_nonfinite)
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise DataError(f"invalid UTF-8 JSON: {exc}") from exc
    if not isinstance(obj, dict):
        raise DataError("source must be a JSON object")
    return obj


def _integer(value: Any, label: str, minimum: int = 0) -> int:
    if type(value) is not int or value < minimum:
        raise DataError(f"{label} must be an integer >= {minimum}")
    return value


def _boolean(value: Any, label: str) -> bool:
    if type(value) is not bool:
        raise DataError(f"{label} must be a boolean")
    return value


def _text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise DataError(f"{label} must be a nonempty string")
    return value


def _number(value: Any, label: str, minimum: float = 0) -> float:
    if type(value) not in (int, float) or not math.isfinite(value) or value < minimum:
        raise DataError(f"{label} must be a finite number >= {minimum}")
    return value


def _identity(src: Any, task_id: Any, goal: Any) -> tuple[str, str, str]:
    parts = tuple(_text(value, label) for value, label in
                  ((src, "src"), (task_id, "task_id"), (goal, "goal")))
    if any("|" in part for part in parts):
        raise DataError("record identity fields cannot contain '|'")
    if goal not in ("size", "speed"):
        raise DataError(f"unknown goal: {goal}")
    return parts


def _counts(rows: list[dict[str, Any]], n: int) -> dict[str, Any]:
    valid = [row["v2_cases"] for row in rows]
    attempted = [row["v2_cases"] + row["v2_skipped"] for row in rows]
    return {
        "candidate_goal_records": len(rows),
        "unique_tasks": len({row["task_id"] for row in rows}),
        "requested_attempts_total": n * len(rows),
        "attempted_total": sum(attempted),
        "reference_valid_comparisons_total": sum(valid),
        "reference_skipped_total": sum(row["v2_skipped"] for row in rows),
        "full_attempt_budget_records": sum(value == n for value in attempted),
        "short_attempt_budget_records": sum(value < n for value in attempted),
        "full_valid_comparison_budget_records": sum(value == n for value in valid),
        "fewer_valid_comparisons_than_requested_records": sum(value < n for value in valid),
        "min_valid_comparisons": min(valid, default=None),
        "max_valid_comparisons": max(valid, default=None),
    }


def analyze_audit(data: dict[str, Any]) -> tuple[dict[str, Any], set[tuple[str, str, str]]]:
    n = _integer(data.get("n"), "audit.n", 1)
    families = _text(data.get("families"), "audit.families")
    if families != "v2":
        raise DataError("this analyzer expects the published v2 audit")
    rows = data.get("rows")
    if not isinstance(rows, list):
        raise DataError("audit.rows must be an array")
    identities: set[tuple[str, str, str]] = set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            raise DataError(f"audit row {index} must be an object")
        identity = _identity(row.get("src"), row.get("task_id"), row.get("goal"))
        if identity in identities:
            raise DataError(f"duplicate audit candidate/goal record: {'|'.join(identity)}")
        identities.add(identity)
        _boolean(row.get("v2_ok"), "audit.v2_ok")
        _boolean(row.get("tests_pass"), "audit.tests_pass")
        valid = _integer(row.get("v2_cases"), "audit.v2_cases")
        skipped = _integer(row.get("v2_skipped"), "audit.v2_skipped")
        if valid + skipped > n:
            raise DataError(f"audit attempts exceed requested budget: {'|'.join(identity)}")
        if not isinstance(row.get("detail"), str):
            raise DataError("audit.detail must be a string")
        if row["detail"].startswith("mismatch:") and (row["v2_ok"] or valid == 0):
            raise DataError("a mismatch must be a failed record with a reference-valid comparison")
    survivors = [row for row in rows if row["v2_ok"]]
    failures = [row for row in rows if not row["v2_ok"]]
    if _integer(data.get("checked"), "audit.checked") != len(rows):
        raise DataError("audit.checked does not equal the number of rows")
    if _integer(data.get("failed"), "audit.failed") != len(failures):
        raise DataError("audit.failed does not equal the failed-row count")
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[(row["src"], row["goal"])].append(row)
    summary = {
        "input_families": families,
        "requested_attempts_per_record": n,
        "all_records": _counts(rows, n),
        "survivors": _counts(survivors, n),
        "failures": _counts(failures, n),
        "failure_fraction_of_selected_previously_accepted_records":
            len(failures) / len(rows) if rows else None,
        "records_with_reported_mismatch": sum(row["detail"].startswith("mismatch:") for row in failures),
        "failed_without_reported_mismatch": sum(not row["detail"].startswith("mismatch:") for row in failures),
        "tests_failed_records": sum(not row["tests_pass"] for row in rows),
        "total_emulator_executions_including_prechecks": None,
        "by_source_and_goal": [
            {"source": src, "goal": goal, "all_records": _counts(group, n),
             "survivors": _counts([row for row in group if row["v2_ok"]], n),
             "failures": _counts([row for row in group if not row["v2_ok"]], n)}
            for (src, goal), group in sorted(groups.items())
        ],
        "failed_record_ids": sorted("|".join(_identity(row["src"], row["task_id"], row["goal"]))
                                    for row in failures),
        "interpretation": [
            "v2_cases counts reference-valid comparisons, including the failing comparison when one is found.",
            "v2_cases + v2_skipped gives attempts; fewer valid comparisons alone does not establish early termination.",
            "Attempts count differential-loop inputs only; reference calibration and earlier task tests are outside these published counters.",
            "Audit rows omit termination notes; a short attempt budget without a mismatch has an unknown stopping reason.",
            "Survival is the published checker result, not an equivalence proof or independently executed reproduction.",
            "The failure fraction describes selected candidate/goal records, not all tasks or general checker accuracy.",
        ],
    }
    return summary, identities


def analyze_recheck(data: dict[str, Any]) -> tuple[dict[str, Any], set[tuple[str, str, str]]]:
    n = _integer(data.get("n"), "recheck.n", 1)
    rows = data.get("rows")
    if not isinstance(rows, dict):
        raise DataError("recheck.rows must be an object")
    identities: set[tuple[str, str, str]] = set()
    accepted_ids: set[tuple[str, str, str]] = set()
    accepted_counts: list[int] = []
    known_counts: list[int] = []
    for key, row in rows.items():
        parts = key.split("|")
        if len(parts) != 3 or not isinstance(row, dict):
            raise DataError("each recheck row must be an object keyed by src|task_id|goal")
        identity = _identity(*parts)
        identities.add(identity)
        accepted = _boolean(row.get("accepted"), "recheck.accepted")
        _text(row.get("stage"), "recheck.stage")
        if "diff_cases" not in row:
            raise DataError("recheck.diff_cases is required (null is allowed before differential checking)")
        count = row["diff_cases"]
        if count is not None:
            _integer(count, "recheck.diff_cases")
            if count > n:
                raise DataError("recheck.diff_cases exceeds requested budget")
            known_counts.append(count)
        if accepted:
            if count is None:
                raise DataError("accepted recheck row must report diff_cases")
            accepted_ids.add(identity)
            accepted_counts.append(count)
    return {
        "requested_attempts_per_record": n,
        "candidate_goal_records": len(rows),
        "unique_tasks": len({identity[1] for identity in identities}),
        "accepted_records": len(accepted_ids),
        "accepted_unique_tasks": len({identity[1] for identity in accepted_ids}),
        "rejected_records": len(rows) - len(accepted_ids),
        "known_reference_valid_comparisons_total": sum(known_counts),
        "records_with_unknown_valid_comparisons": len(rows) - len(known_counts),
        "accepted_valid_comparisons_total": sum(accepted_counts),
        "accepted_full_valid_comparison_budget_records": sum(value == n for value in accepted_counts),
        "accepted_fewer_valid_comparisons_than_requested_records": sum(value < n for value in accepted_counts),
        "accepted_min_valid_comparisons": min(accepted_counts, default=None),
        "attempted_total": None,
        "reference_skipped_total": None,
        "short_attempt_budget_records": None,
        "elapsed_s_reported": _number(data.get("seconds"), "recheck.seconds"),
        "interpretation": "Attempted counts, skips, and termination notes were not published here; they cannot be reconstructed from diff_cases.",
    }, accepted_ids


def analyze_training(data: dict[str, Any]) -> dict[str, Any]:
    counts = {key: _integer(data.get(key), f"training.{key}") for key in
              ("train_tasks", "train_examples", "val_tasks", "val_examples", "dropped_over_p99")}
    if counts["train_examples"] + counts["dropped_over_p99"] != counts["train_tasks"]:
        raise DataError("training examples and dropped examples do not account for training tasks")
    seconds = _number(data.get("elapsed_s"), "training.elapsed_s")
    steps = _integer(data.get("global_steps"), "training.global_steps", 1)
    losses = data.get("eval_loss")
    if not isinstance(losses, list):
        raise DataError("training.eval_loss must be an array")
    for loss in losses:
        _number(loss, "training.eval_loss[]")
    return {
        **counts,
        "model": _text(data.get("model"), "training.model"),
        "elapsed_s_reported": seconds,
        "elapsed_hours_reported": seconds / 3600,
        "optimizer_steps_reported": steps,
        "seconds_per_optimizer_step_derived": seconds / steps,
        "train_loss_reported": _number(data.get("train_loss"), "training.train_loss"),
        "eval_loss_entries": len(losses),
        "interpretation": "Published training-run metadata only. No independent training, throughput comparison, validation score, or modified-hardware speedup is established by this analysis.",
    }


def analyze_documents(audit: dict[str, Any], recheck: dict[str, Any], training: dict[str, Any]) -> dict[str, Any]:
    audit_summary, audited_ids = analyze_audit(audit)
    recheck_summary, accepted_ids = analyze_recheck(recheck)
    if audited_ids != accepted_ids:
        raise DataError("audit identities do not exactly match accepted recheck identities")
    return {
        "schema_version": 1,
        "evidence_kind": "independent_reanalysis_of_upstream_published_records",
        "candidate_programs_executed": False,
        "upstream_repository": "https://github.com/abundantfrontier/e2m",
        "upstream_control_commit": UPSTREAM_COMMIT,
        "audit": audit_summary,
        "recheck": recheck_summary,
        "training": analyze_training(training),
        "cross_check": {"audit_exactly_covers_accepted_recheck_identities": True},
        "limitations": [
            "The original authors published the audit failures; this recomputation is not a new discovery of those failures.",
            "Candidate assembly and several original datasets are absent from this repository, so this analysis does not rerun the original audit or training.",
            "Published counterexample_args strings are truncated by the upstream writer and are not assumed to be complete replay inputs.",
            "Passing the finite input budget is bounded evidence, not general program equivalence.",
        ],
    }


def source_metadata(root: Path, path: str, raw: bytes) -> dict[str, Any]:
    actual_blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    expected_blob = None
    try:
        proc = subprocess.run(
            ["git", "rev-parse", f"{UPSTREAM_COMMIT}:{path}"], cwd=root,
            check=False, capture_output=True, text=True, timeout=10,
        )
        if proc.returncode == 0:
            expected_blob = proc.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return {
        "repository_path": path,
        "size_bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "git_blob_sha1": actual_blob,
        "upstream_commit_blob_sha1": expected_blob,
        "matches_upstream_control": actual_blob == expected_blob if expected_blob else None,
        "source_url": f"https://github.com/abundantfrontier/e2m/blob/{UPSTREAM_COMMIT}/{path}",
    }


def analyze_repository(root: Path) -> dict[str, Any]:
    documents: dict[str, dict[str, Any]] = {}
    sources: dict[str, dict[str, Any]] = {}
    for name, path in SOURCE_PATHS.items():
        raw = (root / path).read_bytes()
        documents[name] = load_json(raw)
        sources[name] = source_metadata(root, path, raw)
        if sources[name]["matches_upstream_control"] is False:
            raise DataError(f"{path} differs from the pinned upstream control")
    result = analyze_documents(**documents)
    result["sources"] = sources
    result["all_sources_match_upstream_control"] = (
        True if all(source["matches_upstream_control"] is True for source in sources.values()) else None
    )
    result["analysis_script_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--output", type=Path, help="Write JSON here; stdout when omitted")
    args = parser.parse_args(argv)
    try:
        result = analyze_repository(args.repo_root)
        text = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.output:
            inputs = {(args.repo_root / path).resolve() for path in SOURCE_PATHS.values()}
            if args.output.resolve() in inputs:
                raise DataError("output must not replace an input source")
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(text, encoding="utf-8")
        else:
            print(text, end="")
    except (DataError, OSError) as exc:
        parser.exit(2, f"error: {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

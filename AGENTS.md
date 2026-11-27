# AES E2M research instructions

## Scope and baseline

This branch is the independent AI Embedded Systems research extension of
Abundant Frontier Institute's E2M. Upstream control commit:
`e41b43e602b21331789afb9b8ed19a7d1f6fe3ce`.

Read `DESIGN.md`, `ROADMAP.md`, and `EXPERIMENTS.md` before research changes.
Preserve `LICENSE`, `NOTICE`, `THIRD_PARTY.md`, published upstream results,
and the upstream implementation as the historical control. Put the initial
AES work in `research/aes_e2m/`, `tests/aes_e2m/`, and `results/aes-e2m/`.
Do not silently change the baseline or represent a regenerated dataset as
the original training mix.

## Evidence and experimental discipline

- Distinguish PROPOSED, OBSERVED, TESTED, VERIFIED, BLOCKED, and UNKNOWN.
- Record exact source commit, inputs/hashes, commands, dependencies,
  hardware, seeds, budgets, logs, failures, and unrun checks for each run.
- A finite test pass is bounded evidence, not an equivalence proof. Report
  attempted, valid, skipped, mismatching, and inconclusive comparisons.
- Use matched execution budgets and account for reference execution and
  probe-selection cost. Keep task/candidate and seed reuse explicit.
- Development feedback may guide proposals. A final evaluator cannot feed
  proposal selection or repair; exposed evaluation data becomes development
  data for later experiments. Freeze hypotheses before final evaluation.
- Preserve negative results. Do not discard failures from denominators or
  treat partial runs as complete. Distinguish upstream-record reanalysis
  from independently executed measurements.
- Kairo is a research connection, not an installed dependency or proven
  machine-code equivalence engine. Proposals have no evidence authority.

## Implementation and shared machines

Prefer a small deterministic experiment over new orchestration. Keep changes
focused and use existing E2M interfaces. Read relevant code before changing
it; add tests for concrete behavior or experimental validity.

Inspect the actual checkout, hardware, running jobs, and existing resource
locks before work on Jarvis or Sager. Historical wiki or hardware descriptions
do not establish current access or free resources. Do not remove another
job's lock, alter clocks/firmware/boot settings, or start paid infrastructure
as a side effect of a benchmark. Separate host configuration comparisons from
the initial stock baseline.

## Collaboration and handoff

Use `research/aes-e2m` in `nawnie/e2m` for this work. Preserve other workers'
changes. Commit only reviewed task files; do not force-push or alter main as
part of the research setup. Before publication, remove private source text,
host identifiers, credentials, and local paths from public result metadata.
Report commands run, observed results, remaining blockers, and the next
concrete experiment. A prepared command is not an executed result.

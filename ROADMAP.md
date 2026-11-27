# AES E2M research roadmap

Protocol v0.1 · 2026-11-26 (America/New_York)

**First deliverable:** a reproducible CPU baseline and bounded verification
result with raw evidence. A faster training run, a new model and an adaptive
verifier are separate milestones. Completion is established by committed run
receipts in `results/aes-e2m/`, not by this plan.

## Experiment sequence

| ID | Question and work | Prerequisite | Exit evidence | Initial state |
| --- | --- | --- | --- | --- |
| AES-E2M-001 | Reproduce accessible upstream behavior; separate public-record analysis, CPU harness, model evaluation and training reproduction | Pinned source and manifests | Commands/logs; per-test failures/skips; starter scores; source/data/config hashes; explicit reproduction tier | CPU stage ready; exact training stage blocked by missing original data and unqualified GPU host |
| AES-E2M-002 | Measure stock training throughput, then compare an independently authorized host configuration | 001's qualified data/model/GPU baseline | Matched workload; warm-up and repeated paired measurements; memory, thermals, power and correctness; exact configuration difference | Planned; no host configuration change authorized by this plan |
| AES-E2M-003 | Make verification coverage and uncertainty explicit | CPU control and hand-checked regression fixtures | Reproducible false-acceptance/incompleteness examples; conservative outcome accounting; no changes to historical control | First implementation experiment |
| AES-E2M-004 | Do informative probes find faults more efficiently than random and coverage-guided probes? | 003, cost accounting, frozen candidate bank and separated final evaluator | Paired results under execution and wall-time budgets; full denominators; selector overhead; negative controls; final evaluation | Protocol only |
| AES-E2M-005 | Does output representation help: AT&T assembly, hexadecimal bytes or constrained instruction records? | Qualified model evaluation and 003's checker | Matched base model/tasks/training compute; emitted tokens/bytes; decode validity; correctness; full image size; cost | Protocol only |
| AES-E2M-006 | Can a small specialized instruction model justify its training cost? | 005 demonstrates a representation/data opportunity | From-scratch and fine-tuned controls with explicit compute/data budgets; heldout semantic correctness and cost | Deferred until prior evidence supports it |
| AES-E2M-007 | Does the approach transfer to a bounded embedded ISA? | Stable x86-64 experiment and a specified RISC-V target | Compiler/reference validation, ABI and memory contract, emulator tests, target measurements | Deferred; no RISC-V support claimed |

## Phase 1: establish the control

Preserve upstream commit `e41b43e602b21331789afb9b8ed19a7d1f6fe3ce`.
Collect a clean-source receipt, install a separate environment, run the existing
CPU tests and starter compiler comparison, and reanalyze the public Round 7
records. Record unsupported backends and missing dependencies as skips or
blockers. Preserve baseline failures before any proposed repair.

The first report must distinguish upstream's published result from new work.
The broader-input audit rejecting 16 of 61 previously accepted candidate/goal
records is already upstream evidence
([audit.json](results/round7/audit.json)). Independently recomputing that count
does not reproduce candidate execution or discover the original failures.

**Go:** baseline inputs, commands, execution status and results are auditable.
**Reduce:** a missing optional backend limits the stated scope.
**Stop a claim:** an inaccessible training mix or missing raw candidates prevents
exact reproduction of that specific stage. Continue the accessible stages.

## Phase 2: make the checker experiment trustworthy

Start with a deterministic corpus of small, understandable functions and
known counterexamples. Include correct implementations, deliberately wrong
implementations, an invalid reference, insufficient valid cases and a forced
resource exhaustion. Confirm the report cannot mistake incomplete evidence
for a completed check. Add execution-image identity regressions where two
programs share `.text` but differ in read-only data.

Then freeze task-family partitions, the candidate bank and the evaluation
contract for the random/coverage/adaptive comparison. The pilot is for
debugging and setting the final budget. Pilot-exposed cases cannot later serve
as independent final evidence. Choose statistical precision/sample size from
the pilot before opening final evaluation; a tiny convenience corpus cannot
support a general effectiveness claim.

**Go:** negative controls are detected and costs/outcomes reconcile.
**Reduce:** retain a useful deterministic verifier if adaptive selection adds
cost without benefit.
**Stop:** leakage, invalid input domains or mismatched budgets invalidate the
comparison; preserve the run and repair the protocol before repeating it.

## Phase 3: qualify local training

Jarvis is the planned GPU worker; Sager is the planned CPU verifier and
independent reviewer. Verify current hardware, checkout, data and running work
on each host. Stage the exact model/tokenizer revision and data manifests,
perform a short memory/admission run, then launch the full measured training
baseline. The upstream CLI's resource and deadline behavior must be handled
by a reviewed current AES run lifecycle, not assumed from historical scripts.

The original 7B QLoRA summary reports 10,699 seconds for 1,260 optimizer steps
([summary.json](results/runs/qlora7b-v2/summary.json)). A 1.3-hour target would
require about 2.29 times that average throughput for the same workload. It is
an unmeasured stretch target across different hardware, not a forecast or
delivery commitment. BF16 compute is already configured in upstream QLoRA;
that fact supplies no evidence for an additional host-configuration speedup.

If exact original training data cannot be obtained, preregister a regenerated
dataset as a separate experiment with its own hashes, data construction costs
and validation. Do not silently rename it "the reproduced original run."

## Publication and collaboration

Publish the smallest validated increment: manifest, scripts, results, negative
cases, limitations and reproduction instructions. Attribute upstream findings
and keep attribution/license files intact. Use the existing fork for reviewed
changes. An upstream pull request should contain a focused independently
tested improvement, rather than the entire research roadmap.

The research branch and its reports do not imply that a message, collaborator
review, remote run or upstream acceptance occurred. Any later communication
must identify the specific published result and its actual validation scope.

## Next concrete move

Finish AES-E2M-001's CPU evidence package and execute AES-E2M-003's smallest
meaningful regression experiment. In parallel, qualify the Jarvis/Sager run
environment and locate the original data through already authorized channels.
Keep 002 and 004–007 as gated experiments until their prerequisites are met.

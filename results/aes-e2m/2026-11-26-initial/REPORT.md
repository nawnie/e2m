# AES E2M initial CPU evidence

November 26, 2026 (America/New_York); execution receipts use UTC.

**Result:** the accessible CPU harness runs, all 20 supplied starter candidates
pass their fixed tests, and the new AES result-policy tests pass. The unchanged
upstream suite has six retained failures. A controlled real-emulator diagnostic
demonstrates that `diff_check` can return `ok=True` after an incomplete budget;
the additive AES adapter returns `inconclusive` for that trace.

This is an initial research increment, not a trained model, an adaptive-probe
efficacy result, an equivalence proof, or full historical Round 7 reproduction.

## Source and environment

- Upstream: [Abundant Frontier Institute E2M](https://github.com/abundantfrontier/e2m/tree/e41b43e602b21331789afb9b8ed19a7d1f6fe3ce), commit `e41b43e602b21331789afb9b8ed19a7d1f6fe3ce`.
- `environment.json` verifies all **257 upstream tracked blobs** against that
  commit: zero changed or missing files. AES code and tests are additions.
- Linux x86-64, Python 3.12.14, GCC 14.2.0, GNU Binutils 2.44,
  Unicorn 2.1.4, Capstone 5.0.9, pyelftools 0.33, pytest 9.2.0.
- CPU reported Intel Xeon Platinum 8573C, nine visible/affinity CPUs. This is
  the current workspace, not Jarvis or Sager; visible CPUs are not a reservation.
- CPU PyTorch 2.15.0+cpu and Transformers 5.24.1 were installed for test-module
  imports. This differs from upstream's documented CUDA training environment.
  No GPU training, model download, or remote host run occurred.

The environment receipt records package versions, input hashes, research-code
hashes and source comparison. The Git parent at capture is the upstream
commit because the additions had not yet been committed; the research-code
hashes identify the executed additions. The portable release manifest records
the final published commit separately.

## Executed checks

| Check | Observed result | Evidence |
| --- | --- | --- |
| Original upstream test suite, excluding new AES tests | **206 passed, 6 failed, 50 skipped** out of 262 | `upstream.txt`, `upstream.xml`, `upstream-receipt.json` |
| Starter GCC baselines at O0, O2 and Os | **60/60 task/optimization cases passed**, included in the upstream total | `upstream.xml` |
| Supplied GCC O2 candidate scoring | **20/20 tasks passed**, pass@1 1.000 on fixed tests | `starter-score.json`, `starter-score.md` |
| New AES analyzer and verification tests | **26 passed**, plus 16 unittest subtests reported by pytest | `aes.txt`, `aes.xml`, `aes-receipt.json` |
| Four-arm real-emulator diagnostic | All six declared mechanism checks passed | `deadline-demo.json`, `deadline-demo-receipt.json` |
| Upstream-record reanalysis | Source hashes match the pinned inputs; audit/recheck identities reconcile | `published-analysis.json` |
| Control preservation | All 257 upstream blobs unchanged | `environment.json` |

The first attempt stopped at collection with six missing-PyTorch errors. After
CPU PyTorch was installed, collection stopped with four missing-Transformers
errors. Those attempts are retained as `upstream-initial.*` and
`upstream-imports.*`. After the import dependencies were installed, the full
262-case suite above ran. No test was rewritten or excluded to conceal a
failure. Optional backend tests used their original skip rules.

### Six upstream failures

| Test | Observed cause |
| --- | --- |
| `test_heldout_covers_both_benchmarks_and_stays_out_of_train` | `tasks/scaled.jsonl` is absent; the test cannot complete its training/heldout comparison |
| `test_gpu_hours_and_budget_gate` | The current date is after the historical November 18 deadline |
| `test_remaining_after_round2_hours` | The same historical deadline closes the budget gate |
| `test_dry_run_plans_a_then_b` | The dry-run logging path reads a nonexistent home-directory `gpu.lock` |
| `test_acquire_gpu_lock_overwrites_stale` | The fixture assumes PID 1 is not alive; PID 1 is alive in this environment |
| `test_heldout_distinctive` | Original HumanEval/MBPP source files under `datasets/heldout/` are absent; the name list is empty |

There were **29 QEMU skips** and **21 Rust skips** because those executables
were unavailable. These failures/skips limit reproduction; they are not
evidence of model correctness or an observed training leak. The missing-source
name-filter behavior warrants a later focused fail-closed improvement.

The upstream fuzz tests also ran, but some corpus bytes come from
`os.urandom`; a seed alone does not reproduce that corpus. This run therefore
supplies robustness evidence, not an exact-byte fuzz replay. Fork-related
deprecation warnings are retained in the suite log.

## New bounded diagnostic

The fixture returns a signed 64-bit input. Its reference bytes are
`4889f8c3` (return input); the deliberately wrong candidate is `31c0c3`
(return zero). There are 100 explicit inputs: 60 zeroes followed by 40 ones.
The instruction cap is explicit, avoiding automatic reference calibration.
The complete corpus, bytes, hashes, profiles and counterexample are saved.

| Arm | Attempts | Reference-valid comparisons | Reference skips | Upstream `ok` | AES verdict |
| --- | ---: | ---: | ---: | --- | --- |
| Wrong candidate; injected deadline after input 60 | 60 | 60 | 0 | true | inconclusive |
| Wrong candidate; real clock, enough budget | 61 | 61 | 0 | false | rejected; counterexample is input 1 |
| Correct identity candidate | 100 | 100 | 0 | true | pass_bounded |
| Reference deliberately traps for nonzero inputs | 100 | 60 | 40 | true | inconclusive under the required 100-valid-comparison profile |

Only the first arm's differential-checker clock is replaced. Machine-code
execution, ABI checks and candidate entry-state perturbation use real Unicorn.
This is a designed mechanism test, not a natural timeout or false-acceptance
frequency measurement. The strict valid-comparison requirement is an explicit
profile choice; another profile can allow a declared number of reference skips.

**Scope limit:** the revealing inputs are already in the fixture's fixed test
suite. Round 7's preceding full fixed-test gate would reject this particular
wrong candidate before differential checking. This does **not** demonstrate
an end-to-end Round 7 acceptance bypass. It isolates the low-level checker's
handling of unfinished budgets. The adapter changes result classification;
it does not add smarter input selection or improve machine-code generation.

## Independent reanalysis of published records

The original authors already published the 16 audit failures. Our new work
recomputes their records with input validation and correct denominators.

| Measure | Recomputed value |
| --- | ---: |
| Original recheck records / distinct tasks | 64 / 52 |
| Previously accepted and audited records / distinct tasks | 61 / 50 |
| Audit failures / distinct affected tasks | 16 / 12 |
| Audit survivors / distinct tasks | 45 / 40 |
| Survivors completing 5,000 attempts | 45 |
| Survivors with 5,000 valid comparisons | 26 |
| Survivors with fewer valid comparisons | 19 |
| Minimum valid comparisons among survivors | 4,304 |
| Survivor valid comparisons / reference skips | 219,546 / 5,454 |

All surviving audit records consumed 5,000 attempts. Their fewer valid
comparisons are explained by reference skips, not inferred early termination.
The original recheck omits skip/termination fields, so those totals remain
unknown. Counterexample strings in the published audit may be truncated.
These records count differential-loop inputs, not all emulator starts or
reference calibration cost.

The historical QLoRA summary reports 10,699 seconds and 1,260 optimizer steps
(8.4913 seconds per optimizer step). No independent training or speedup was
measured. The earlier 1.3-hour idea remains an unmeasured stretch target.

## Reproduce and continue

Use [LOCAL_SETUP.md](../../../LOCAL_SETUP.md) for branch/Drive-patch application,
pinned CPU dependencies and exact commands. The package preserves full result
JSON and test receipts. Text/XML logs replace workspace/runtime/home paths
with placeholders, remove the XML hostname field and trim trailing display
whitespace; outcome fields are unchanged. `log-sanitization.json` records
before/after hashes.

Next: replay this package on the local checkout, capture the actual Jarvis
and Sager environments, then build the retained candidate bank for the
v2-random/coverage/adaptive comparison. Exact historical training and Round 7
reruns require the omitted original data/candidate artifacts. Model training,
Kairo integration, adaptive-selection benefit, modified-hardware speedup,
direct-byte neural generation and RISC-V support remain unexecuted proposals.

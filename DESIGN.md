# AES E2M research design

Protocol v0.1 · 2026-11-26 (America/New_York) · **PROPOSED research design**

## Objective and control

Find out whether stronger verification and informative counterexamples improve
bounded machine-code generation enough to justify their cost. Start by
reproducing the accessible E2M harness and measuring its limits. Train a new
model only after the experiment can distinguish a real improvement from a
checker accepting an incorrect program.

The historical control is Abundant Frontier Institute E2M at
`e41b43e602b21331789afb9b8ed19a7d1f6fe3ce`. Work lives in the independent
`research/aes-e2m` branch of [nawnie/e2m](https://github.com/nawnie/e2m).
Upstream code, published results and attribution remain intact. The initial
extension uses `research/aes_e2m/`, `tests/aes_e2m/` and `results/aes-e2m/`.
An experiment result must name its own source revision as well as the control.

## Design options

| Option | Mechanism | Benefit | Main cost or failure mode | Decision |
| --- | --- | --- | --- | --- |
| Minimal deterministic experiment | A Python runner, immutable input manifests, existing E2M assemble/emulate interfaces, append-only result rows | Easy to inspect, rerun and compare; no service dependency | A small corpus can overstate generality; explicit denominators are essential | **Choose first** |
| Conventional scalable service | Queue CPU evaluations and GPU generation separately; artifact store and scheduler | Higher throughput and multi-host scheduling | Scheduling, retries and cache identity can obscure what actually ran | Consider after one valid experiment |
| Experimental adaptive verifier | Select probes from behavior uncertainty or candidate disagreement; use Kairo-inspired proposal/authority separation | May expose useful counterexamples earlier | Selector overfitting, hidden evaluation leakage, invalid inputs and selection cost | A measured experimental arm, never the evaluator's authority |

A new orchestration system is not required for the first result. The existing
E2M execution API already accepts raw instruction bytes and hexadecimal input
([assemble.py](e2m/harness/assemble.py)). Direct-byte generation therefore
needs a representation experiment, not a new machine-code execution path.

## Evidence flow

1. **Freeze the experiment manifest.** Pin source and model revisions, complete
   execution-image hashes, task/candidate partitions, generators, seeds,
   semantic input domains, budgets and acceptance rules.
2. **Create or load a candidate.** Preserve its complete representation and
   derivation. Deduplicate by execution image, not only `.text`; record read-only
   data, architecture, layout, entry point and ABI.
3. **Run development checks.** Generated inputs must satisfy the declared
   domain. Reference execution, candidate execution and probe selection all
   consume recorded budget. Counterexamples may inform development repair.
4. **Freeze the candidate and selector.** Hash the selected checkpoint, code,
   configuration and evaluation manifest before final evaluation.
5. **Run final evaluation independently.** The evaluator receives frozen
   artifacts; it returns results after selection ends. It cannot feed repair,
   rank proposals or decide a stopping point during development.
6. **Report every outcome.** Preserve incomplete runs, failures, negative
   controls, raw counterexamples and costs. Publish claims only at the scope
   the evidence supports.

The final evaluator is a process boundary and an experimental rule, not merely
a different random seed. Its test inputs and expected answers are withheld
from the selector and repair loop. Commit the evaluator manifest/hash before
the run; a separate operator/process retains the test material until freeze.
If a shared checkout makes that separation unenforceable, call the evaluation
"development evaluation" and do not claim a sealed holdout. Once results
influence the design, that evaluation set is spent for subsequent selection.

## Verification semantics

Keep upstream `diff_check` unchanged as the control
([diff.py](e2m/harness/diff.py)). Its `ok` field is the result of its own finite
policy; it is not a proof of equivalence. The AES experimental report will use
these distinct outcomes:

| Outcome | Required evidence |
| --- | --- |
| Counterexample found | Candidate and a valid reference execution disagree, or candidate violates the declared execution contract |
| Budget completed without a found counterexample | Declared attempt/execution budget completed and required valid-comparison quota met; explicitly bounded evidence |
| Inconclusive | Time, resource, coverage or valid-comparison requirement was not met |
| Invalid experiment | Corrupt inputs, provenance failure, evaluator leakage, misconfigured arm or unsupported semantics |

Report requested attempts, actual attempts, valid comparisons, reference
failures/skips, candidate failures, mismatches, reference and candidate starts,
instruction counts, and elapsed time. State each stopping reason. A reference
that crashes or times out supplies no correctness label for that input. Also,
a clean reference execution does not prove that a generated C input avoids
undefined behavior: domain constraints need independent review.

The proposed full-image fingerprint includes architecture/ABI, entry address,
text bytes/address, read-only bytes/address and layout. Hashes support identity
and provenance; they do not establish correctness or semantic equivalence.

## Kairo relationship

[Kairo](https://github.com/nawnie/kairo) is the related AES research project:
learning bounded behavior through observations, choosing informative queries,
separating proposals from evidence authority, and abstaining when evidence is
insufficient. The first E2M experiment borrows these principles. It does not
depend on a running Kairo service, modify Kairo, or claim Kairo can prove general
machine-code equivalence.

An adaptive selector may propose a probe or a candidate. The deterministic
runner validates the input, executes the declared comparison, records cost,
and decides the bounded result. Selector confidence is not an acceptance
criterion. A simple rule-based adaptive arm should precede a learned selector
so that any benefit can be attributed to probe choice before model capacity.

## Hardware and work allocation

| Role | Planned machine | Scope | Admission evidence required |
| --- | --- | --- | --- |
| Initial CPU reproduction | Current Linux x86-64 workspace | Harness tests, starter compiler baselines, published-record analysis | Installed versions, compiler/backend availability, exact input hashes and logs |
| GPU training and generation | Jarvis, reported RTX 4070 Ti Super 16 GB | 1.5B smoke first; memory-qualified 7B QLoRA after data qualification | Current hardware/driver, free VRAM, running jobs, source/data identity and owned resource allocation |
| CPU verification and independent review | Sager, reported i9-13900HX and RTX 4070 Laptop 8 GB | Replay frozen candidates, verification sweeps, result checks | Current host access, compiler/backend compatibility and experiment manifest |

These are planned roles, not evidence that a remote job has started. Linux
x86-64 is the upstream execution environment; Windows/WSL choices must be
verified on the actual hosts. Give paired arms the same machine/backend and
avoid comparing Jarvis timing to Sager timing as an algorithmic improvement.

The [upstream README](README.md) reports a 24 GB RTX 3090 and its training
software versions. AES hardware differs. Record both the requested baseline
configuration and the actually resolved environment; a substitution requires
an explicit deviation. Do not change clocks, firmware, boot settings or shared
services to make the initial baseline fit.

## Current limits and next decision

The repository contains starter tasks, heldout tasks, configs and public
summary records. [docs/DATA.md](docs/DATA.md) identifies omitted training data
and per-candidate outputs. Rebuilding a mix can produce a new independent
replication, but does not recover the exact original bytes automatically.
Public heldout tasks already inspected during this work remain useful for
historical comparison; they are not a fresh sealed final set for AES research.

Complete the accessible CPU control and its evidence package first. Then run
AES-E2M-003's bounded verification regressions. Open AES-E2M-004 only when the
cost accounting and final-evaluation separation are implemented and reviewed.
Detailed gates and commands are in [EXPERIMENTS.md](EXPERIMENTS.md); dependency
order and stopping decisions are in [ROADMAP.md](ROADMAP.md).

The companion [LOCAL_SETUP.md](LOCAL_SETUP.md) provides the local checkout and
portable-change handoff. A Drive copy is a dated export; it does not establish
continuous synchronization or that the local checkout already contains the
changes. Verify the base revision and preserve local dirty work before applying
an exported patch or overlay.

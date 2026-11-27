# AES E2M: copy the work into your local checkout

November 26, 2026 (America/New_York) · initial tested research increment

## Start here

This increment adds the research protocol, a conservative result adapter,
replayable diagnostic fixtures, a published-record analyzer, tests and actual
CPU run receipts. It preserves every file from upstream commit
`e41b43e602b21331789afb9b8ed19a7d1f6fe3ce` unchanged.

- Research branch: [nawnie/e2m — research/aes-e2m](https://github.com/nawnie/e2m/tree/research/aes-e2m).
- Current result: [initial report](results/aes-e2m/2026-11-26-initial/REPORT.md).
- Project instructions: [AGENTS.md](AGENTS.md).
- Design and next experiments: [DESIGN.md](DESIGN.md), [ROADMAP.md](ROADMAP.md), [EXPERIMENTS.md](EXPERIMENTS.md).

The Drive export contains the same additions in `files/`, a Git patch and a
SHA-256 manifest. It contains no virtual environment, model weights, private
wiki material, credentials or full replacement repository. It is a dated
snapshot, not a background synchronization service.

## Option A: fetch the research branch

From your local repository, inspect your current work first:

```bash
git status --short
git rev-parse HEAD
```

With a clean checkout, fetch the exact research branch and create a local
branch. The explicit URL works even if your `origin` still points upstream:

```bash
git fetch https://github.com/nawnie/e2m.git research/aes-e2m
git switch -c research/aes-e2m --no-track FETCH_HEAD
```

If you already have that local branch, inspect its status and history before
updating it. Preserve uncommitted work in your existing workflow; these
instructions do not reset, delete, force-push or overwrite it. Do not also
apply the Drive patch after fetching the same changes.

## Option B: apply the Drive patch

Download and extract `aes-e2m-initial-2026-11-26.zip` outside the checkout.
The base must be the upstream commit printed above. From a clean checkout at
that base, replace the example patch path with your actual download path:

```bash
git switch -c research/aes-e2m
git apply --check /path/to/aes-e2m-initial.patch
git apply /path/to/aes-e2m-initial.patch
git status --short
```

The check must succeed before applying. If the base or existing files differ,
review those differences; do not force an application. The patch adds files
only. `files/` is also available for manual inspection/copying, preserving its
relative paths. Copying the overlay is an alternative to the patch, not an
additional installation step. Verify copied file hashes against the package's
`manifest.json`.

## CPU environment and first replay

The tested execution environment is Linux x86-64 with Python 3.12, GNU GCC,
`as`/`ld` and libseccomp. The observed run used GCC 14.2.0 and Binutils 2.44.
For a Windows installation, run the harness in a qualified Linux/WSL2 x86-64
environment with those tools; native Windows execution has not been tested.
Git fetching and patch inspection can be done with your existing Git client.

Use a fresh, separate `.venv-cpu` for this CPU replay. The pinned dependencies
below are the environment actually tested here, not the original author's
CUDA training stack. Do not use this CPU PyTorch environment for GPU training.

```bash
e2m_exclude_path=$(git rev-parse --git-path info/exclude)
printf '\n.venv-cpu/\n' >> "$e2m_exclude_path"
uv venv --python 3.12 .venv-cpu
uv pip install --python .venv-cpu/bin/python \
  --index-url https://download.pytorch.org/whl/cpu 'torch==2.15.0+cpu'
uv pip install --python .venv-cpu/bin/python \
  -r research/aes_e2m/requirements-cpu.txt
uv pip install --python .venv-cpu/bin/python --no-deps -e .

export E2M_EMU_BACKEND=unicorn
mkdir -p runs/aes-e2m/local-replay
.venv-cpu/bin/python -m research.aes_e2m.environment \
  --output runs/aes-e2m/local-replay/environment.json
.venv-cpu/bin/python -m research.aes_e2m.analyze_published \
  --output runs/aes-e2m/local-replay/published-analysis.json
.venv-cpu/bin/python -m research.aes_e2m.deadline_demo \
  --output runs/aes-e2m/local-replay/deadline-demo.json
.venv-cpu/bin/python -m pytest tests/aes_e2m \
  --junitxml=runs/aes-e2m/local-replay/aes.xml
```

Expected bounded result: 26 tests pass (pytest also reports 16 unittest
subtests), and `deadline-demo.json` has `ok: true`. The diagnostic's four
arms are documented in the report. It isolates the low-level differential
checker; it is not an end-to-end Round 7 acceptance bypass or a measured
natural false-acceptance rate.

For the original CPU suite and starter score:

```bash
.venv-cpu/bin/python -m pytest tests --ignore=tests/aes_e2m \
  --junitxml=runs/aes-e2m/local-replay/upstream.xml
.venv-cpu/bin/python -m e2m.score \
  --tasks tasks/starter.jsonl --candidates tasks/gcc-O2-cands.jsonl \
  --baseline O2 --k 1 \
  --out-json runs/aes-e2m/local-replay/starter-score.json \
  --out-md runs/aes-e2m/local-replay/starter-score.md
git diff -- tasks/starter.jsonl
```

The upstream suite had 206 passes, 6 failures and 50 skips in this workspace.
Read the report before interpreting a different local count. QEMU and Rust
were unavailable here; original scaled/benchmark source datasets were absent;
dated deadline and lock assumptions also failed. These were retained, not
patched away. A passing starter score covers 20 supplied candidates and their
fixed tests, not the trained models.

The module paths above assume you run from the repository root. `research/`
is an independent research directory, not an installed E2M package extension.
The `.venv-cpu/` directory is excluded by the local `.git/info/exclude` entry
above; the upstream tracked ignore file is unchanged.

## Jarvis and Sager handoff

Jarvis is the planned GPU training/generation host; Sager is the planned CPU
verification host. Run the environment capture on each actual host and retain
its output before assigning timing comparisons or launching models. Hardware,
resource ownership, source/data identity and current connectivity still need
local verification. No remote job was started by this handoff.

Exact 7B training reproduction is blocked by missing original inputs such as
`data/scaled/sft_lora2.jsonl` and `tasks/scaled.jsonl`. Model/adapter revisions
and a separate GPU environment also need qualification. The old evaluation
launchers contain a November 18 deadline and GPU-lock assumptions; a new
current run lifecycle is a separate implementation step. Follow the explicit
gates in [EXPERIMENTS.md](EXPERIMENTS.md).

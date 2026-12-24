# Reproduce the DPC experiments

Run from the repository root. Read [protocol 1](PROTOCOL.md) first. It was frozen at bc2f76839e55537b3dcb8829d82cda7e8f2cb18c. Run in a fresh checkout. Output files in results/ are overwritten. Use only an isolated local machine with no production credentials. Record the toolchain, hardware and outcomes of missing or failed trials. There is no paid API requirement.

The evaluation machine ran macOS on an Apple M6 (arm64, Darwin 27.2.0), Python 3.12.15, Node 26.15.1, stable Rust 1.100.1 and Java 25. Testing overlapped with builds. The timings describe this run only. Install Lean 4.19.0, TLC from TLA+ tools v1.8.0, Tectonic 0.17.0, uv, rustup stable, Node and npm. Use a release build of Golem 1.6.6 with the local server. Set GOLEM and TLA_JAR to absolute paths.

## Independent layers

```sh
mkdir -p .tools
uv venv --python 3.12
uv pip sync requirements.txt
. .venv/bin/activate
bash eval/lean.sh
python eval/mutations.py
bash eval/tlc.sh
python eval/admission.py
python eval/orders.py
python eval/faults.py
python eval/parked.py >results/parked.csv
(cd eval/lifetime && "$(rustup which cargo)" run --locked --release) >results/lifetime.csv
```

Admission enumerates occupancy vectors and uses Z3 to look for a violating integer assignment. The schedule explorer considers ten labeled attempts, including disabled steps. Each X loses volatile state. U and V during downtime are processed before recovery retries. The supplementary random order distribution is not uniform. The quota probe is a separate witness at the end of each trace. An unavailable lookup is a progress loss, not an authority violation. The traces are abstractions. They are not OS thread interleavings.

The fault harness uses a temporary SQLite file and a worker subprocess. The provider holds a separate in-memory database. The child receives only protocol messages. These are not adversarial sandbox tests. A cut at send follows provider ingress, before reply. A cut at acceptance follows a positive response, before local settlement. No-crash rows duplicate control conditions. The expired provider is modeled after expiry. The one-key trial cannot discriminate every provider contract. The capacity experiment is separate.

## External boundaries

```sh
(cd eval && npm ci --ignore-scripts)
node eval/adapters.mjs
python eval/adapters.py
bash eval/maka.sh
bash eval/golem.sh
```

Temporal uses the SDK local test server download. The Chord adapter uses a local facet, Cordis a plugin activation, LangGraph a graph invocation and Temporal a workflow per application attempt. Set MAKA_DIR to an existing Apache Maka clone containing 7cb0109c31f239467d8ae95df59bfb1caa13b0e9. The driver adds a workload to a disposable archive of the native runtime tests. Golem creates a fresh TS counter application in a temporary home and runs a temporary server on loopback with the default ports free. The host keeps the application job key. Check the counter and delivered keys separately. Test keys are synthetic. Original stdout is excerpted without private paths and setup noise in results/dpc-*.txt. These small probes address admission portability only. They are not an engine ranking.

## Production baseline

The [Sei baseline](https://github.com/seidotdev/sei/commit/7314dae4fc372d83b89ed602bf4c0d2d34f362a7) is public on [research/dpc-7314dae](https://github.com/seidotdev/sei/tree/research/dpc-7314dae). The studies use the exact commit below. The branch is a discovery aid. The commit ID determines the input.

From the DPC root, use a fresh directory for the baseline. This works without GitHub credentials or a pre-existing Sei checkout. The command verifies the fetched commit and checks out a detached worktree without changing any existing branch.

```sh
set -e
mkdir -p .tools
pin=7314dae4fc372d83b89ed602bf4c0d2d34f362a7
SEI_DIR=$(mktemp -d "$PWD/.tools/sei.XXXXXX")
export SEI_DIR
git -C "$SEI_DIR" init -q
git -C "$SEI_DIR" fetch --depth=1 --no-tags https://github.com/seidotdev/sei.git refs/heads/research/dpc-7314dae
test "$(git -C "$SEI_DIR" rev-parse FETCH_HEAD)" = "$pin"
git -C "$SEI_DIR" checkout -q --detach "$pin"
test -z "$(git -C "$SEI_DIR" status --porcelain)"
```

Run the CLI and daemon probes below only inside a disposable macOS guest with no personal credentials or shared folders. The VM check cannot verify that a guest is disposable. Provision the source and drivers in the guest, repeat the checkout there, and keep ample free space for two Rust builds. The candidate is compiled in a temporary export of the original commit.

```sh
DPC_DISPOSABLE_VM=1 bash eval/sei.sh
DPC_DISPOSABLE_VM=1 python3 eval/daemon.py
DPC_DISPOSABLE_VM=1 DPC_UNSIGNED=1 python3 eval/daemon.py
```

The separate storage probes use no plugin executables. Use the same SEI_DIR and run in the research checkout with the virtual environment active.

```sh
bash eval/store.sh
python eval/scale.py
DPC_LARGE=1 python eval/scale.py
python eval/install.py
python eval/population.py
python eval/supplement.py
python eval/stale.py >results/stale.csv
python eval/report.py
```

The replacement baseline used an arm64 macOS 26.5.2 guest, a detached checkout and the official cargo from rustup. The script rejects test binaries outside the fresh target. The results/isolated text excerpts omit local build paths. All earlier host invocations are excluded. A detached checkout and a fresh build cache alone are insufficient isolation for plugin execution. The archive driver appends measurement functions only to a private source export. It calls the actual transaction functions with database fixtures, bypassing RPC, the scheduler loop, and the execution of ready work. It prepares 50 rows per rule. An event test injects the signal even when no wait matches. The idle window has no polling. The driver measures elapsed transaction time and counts all ready rows, even though the returned batch has at most eight. WAL size changes can be zero despite writes. Three samples per cell cannot estimate tail behavior. Nearest-rank p95 and p99 are maxima here. The stale probe updates the generation directly inside a rolled-back transaction. Its guard is an experimental precondition. It does not patch the product.

## Manuscript

Build with `cd paper && tectonic main.tex`. The bibliography is embedded. Keep the author, submission license and release gates under human review. The bounded models do not prove conformance of the Rust code. See the manuscript for scope and negative results.

## Follow-ups

[Protocol 2](PROTOCOL-2.md), [protocol 3](PROTOCOL-3.md) and [protocol 4](PROTOCOL-4.md) are post hoc extensions. Preserve the original results in a second checkout. No addendum changes the original grid. The common job sequence is a, a, b.

After the adapter setup above, run each client probe in the active Python environment.

```sh
for system in cordis chord langgraph temporal maka; do
  python eval/replay.py "$system" || exit 1
done
DPC_REPLAY=1 bash eval/golem.sh
```

The Maka build leaves its test executable path in .tools/maka-bin. Temporal uses its own temporary local server. Golem uses the generated counter template. Each replay requires a fresh actor namespace. The recorded Golem replay restarted the local server on the earlier deployment and used fresh actor names. A first attempt aborted on multi-line CLI output before scoring and was discarded. The decoder now selects a single invocation record. The first response is visible to the observing parent only. No receipt is copied to another client. No engine crash is injected. The claims field counts SQLite host claims only. An empty counter field means no independent actor counter.

The public installation driver exports a temporary store, adds a new test built from the existing fixture setup, and rebuilds after changing the store result types. The candidate in eval/candidate.py applies only to an isolated research export. The daemon variant also changes the control caller. A synchronization point waits after a real failure. The other thread approves version two via the CLI and checks the installation identity before releasing the first result. The unsigned setup originally lacked the identity assertion. Its result is retained as a setup control. The current driver checks the expected identity for both configurations. No production branch is patched.

The TLC reports for DPC and Counted omit local source paths. The first release of the evidence retained only summary lines. The updated script keeps the full reports apart from path normalization. The original 16-way schedule matrix has two switch-defined diagnostics. They do not count realized stale writes or realized capacity overruns. See the independent installation and admission studies. Requests in results/requests.csv are synthetic escalation events with a fixed policy. See results/supplement.txt for stratified denominators.


The unseeded population driver compiles a new integration target from an export of the pinned revision. It reuses the initial setup from an existing workflow fixture. Its DPC_WAIT line reports the number of distinct rules and distinct waiting objects. DPC_WAKE reports the ready count and the number returned in the first batch. This is a functional exercise, independent of the seeded timing grid. It does not run a sandbox.

The scheduled VM build reported nonfatal debug stripping and linker warnings. Both the original and candidate executable were built and the decision in each CSV row comes from the store call. The VM should be discarded after collecting results. Retain unsigned setup outcomes separately. No security or platform isolation claim is inferred from these tests.

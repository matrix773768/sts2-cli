# M1-INFRA-3A reproduction

The independent Rust library exposes the run constructor in `environment`, the policy features and scorer in `policy`, the finite public belief fixture in `belief`, and sampled combat-node diagnostics in `probe`. The executable drives both run and detached combat production. Python schedules whole shards. No per-node language boundary is involved.

## Build

Use Python 3.9+ for preparation and a Rust 1.100.1 Windows GNU toolchain for the measured configuration. On a fresh checkout, use an empty sibling directory for the source and another for the build. The sparse specification reads only the three rule/build crates and their manifests. The input manifest verifies the Git blob identity of each required file. Preserve the upstream notices alongside the local checkout.

```powershell
$pin = '7d6d9e97d5a21e307c4afcd0b2d3eca1c4fecbbb'
git clone -c core.autocrlf=false --filter=blob:none --no-checkout --depth 1 --revision=$pin https://github.com/tfriedel/spire-mentor.git ../spire-source
git -C ../spire-source sparse-checkout set --no-cone '/LICENSE' '/NOTICE' '/PROVENANCE.md' '/sts2-rs/LICENSE' '/sts2-rs/Cargo.*' '/sts2-rs/crates/sts2-core/src/' '/sts2-rs/crates/sts2-core/Cargo.toml' '/sts2-rs/crates/sts2-core/build.rs' '/sts2-rs/crates/sts2-content/src/' '/sts2-rs/crates/sts2-content/Cargo.toml' '/sts2-rs/crates/sts2-content/build.rs' '/sts2-rs/crates/sts2-srchash/'
git -C ../spire-source read-tree -mu HEAD
$d = 'experiments/m1-infra3a'
python "$d/prepare.py" ../spire-source ../infra-build
cargo build --release --manifest-path ../infra-build/Cargo.toml -p infra3a
```

On this Windows host the old MinGW on the system PATH could not link the current Rust runtime. Set `CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER` to the GNU compiler in the Rust toolchain's `lib/rustlib/x86_64-pc-windows-gnu/bin/self-contained` directory if using that toolchain. The measured build used the registry packages in the upstream lock, locally verified against their checksums. No models are needed.

## Measure

Run from the repository root. Each destination is new, and the raw JSONL shards remain local. Use Windows Python for the process CPU, elapsed lifetime and peak working-set counters. The native reference additionally requires the project's privately supplied game DLLs and built headless deployment.

```powershell
$exe = '../infra-build/target/release/infra3a.exe'
python "$d/panel.py" $exe ../infra-panel --modes A,B,C,L2A,L2B,L2C --workers 1,2,4 --first 1000 --count 128
python "$d/audit.py" ../infra-panel ../infra-audit
python "$d/panel.py" $exe ../infra-diagnostic --modes C --workers 1 --first 1011 --count 1 --probe
cargo build --example frontier --bin infra3a --release --features meter --manifest-path ../infra-build/Cargo.toml -p infra3a
python "$d/panel.py" $exe ../infra-allocation --modes C --workers 1 --first 1011 --count 1 --probe
& ../infra-build/target/release/examples/frontier.exe
python "$d/cold.py" <normal-release-exe> ../infra-startup.json
python "$d/verify.py"
python "$d/native.py" <private-headless-dll> <dotnet-9-host> <private-lib-directory> ../infra-native.json
```

## Data contract

A/B/C process a whole Ironclad A0 run. L2A/B/C generate the same B trajectory, fork at every naturally reached combat, and drive the detached fight with the requested policy. The donor continues from its original state. The shard contains decisions with their bound legal menu, public features and selected index, pre-draw observations, and terminal records. Run-level seed identifiers in envelopes are provenance. Only the feature rows, policy identity and public decision ordinal reach the scorer.

`summary.json` stores per-arm admission and timing. `attempts.json.gz` contains every run, room count, detached combat, work counter and process receipt, including failures. `late-public-trace.jsonl.gz` is the complete public trace of seed 1011 in the C single-process panel. Whole-shard digests in the receipts allow checking local regeneration. `audit.py` checks action bindings, record counts and terminal resources, reconciles children against their producing shard, and compares per-seed trace bytes across concurrency. Its terminal agreement checks are internal to the candidate version.

The exact fixture uses rational multiplicities. `Expansion.unresolved` and each child weight have the common `denominator`. The independent sample API preserves unresolved outcomes. `Node::clone` forks and Rust ownership releases a node. The structured provenance key names a fixed fixture and complete action-observation history. Distinct histories stay distinct. Real-run `SampleNode` represents one hypothesis, so it must not be used as a complete posterior. The pre-draw hook is an observer and cannot resume a suspended call stack.

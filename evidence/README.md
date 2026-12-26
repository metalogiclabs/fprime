# CFDP sender restart qualification

The experiment concerns [nasa/fprime#6677](https://github.com/nasa/fprime/issues/6677).
The upstream baseline is ea3fc9362f008c31cad5bc398034f5c789ef207c.
The [candidate](https://github.com/metalogiclabs/fprime/commit/4ec5f75f364f59c9507078f8cde046c2c38a9df3)
adds optional persistent numbering. The candidate alone changes 10 files under
Svc/Ccsds/CfdpManager. Its parent is the baseline. See the component SDD for provisioning.
This experiment is for software qualification on Linux. It is not a flight release.

## Observation

The same Yamcs service stays up throughout the paired test. The upstream engine sends
six Class 2 files as entity 42 in one process. Restarting the original sender exposes
42:1 again. Yamcs still has six files and retains its earlier completed transfer.
The original engine sees an EOF acknowledgment, no FIN and then a timeout and failure.
For the upgrade test we provision H=6 from the known complete test history.
The candidate sends the same payload as 42:7, receives both responses and completes.
The separate live test runs a new process for each file with the same persistent
record. It uses the candidate's volatile mode as the negative control.

## Contract

One deterministic sender owns one exclusive record. The receiver may remember
every exposed ID. There is no clock, peer query or additional source of identity.
A clean path uses all N positive IDs without repetition, in any order, then refuses.
After a commit the reservation is spent even if the caller loses the reply.
A crash may therefore reduce useful capacity. A refusal-only policy requires no
memory but violates the progress condition.

The minimizer enumerates abstract reachable histories and refines by future outputs.
It selects the smallest subset of the supplied fields. At N=255 it reduces 131,074
states to 256 classes. This discovery is conditional on the supplied transition model.
Minimum.lean proves a lower bound for arbitrary encodings by separating histories
across reboots, and constructs a matching counter. N=2^32−1 needs 32 logical bits.
The implementation uses eight bytes for the U32 Gray code plus its complement.
The bit-vector checks use Lean's bv_decide with Lean.ofReduceBool. The cardinality
and abstract safety proofs do not require that axiom. The proof is not a C++ refinement
proof. The OpenSysML model uses a retained prefix as a conservative receiver model
and 0 as refusal. The actual receiver is tested separately.

## Replay

Use Linux x86-64 with Git, GCC, Java 21, Python 3.12 in a virtual environment,
Lean 4.12.0 and the OpenSysML v0.14.1 binary on PATH as sysml. From a clean
working directory containing this evidence directory, run

```bash
python -m pip install -r evidence/requirements.txt
git clone --depth 2 -b fix/cfdp-6677-reserve-before-send https://github.com/metalogiclabs/fprime.git fp
git -C fp checkout 4ec5f75f364f59c9507078f8cde046c2c38a9df3
git clone --no-local fp base
git -C base checkout ea3fc9362f008c31cad5bc398034f5c789ef207c
for tree in base fp; do git -C "$tree" submodule update --init --depth 1; done
bash evidence/replay.sh
```

The runner applies only a test diff to the baseline. It checks the expected failure
and the candidate's complete CfdpManager suite. It relinks test adapters against each
native library. The adapters advance the component scheduler and exchange CFDP
packets with embedded Yamcs 5.14.2 over in-process streams and local pipes.
The 1 Hz ticks are accelerated. The peer uses 600,000 ms retention. No radio,
spacecraft, Pi, UDP transport, hardware reset or physical power cut is simulated.
The test runner also exercises port and playback allocation, abrupt exit after
reservation, encoding boundaries, 64 mixed records and a linker-injected fsync error.

The record must already exist on storage with durable flush. Zero is only safe for
a new namespace. Neither an older valid snapshot nor concurrent independent writers
are covered. The complemented encoding detects many faults, not arbitrary replacement.
Check storage lifetime and synchronous write latency for the intended deployment.
The default null argument still uses volatile numbering. A deployment must opt in.

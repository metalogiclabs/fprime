# Restart safety and conditional allocation progress
Fork-only evidence branch. Do not merge into F Prime. Candidate 4ec5f75f364f59c9507078f8cde046c2c38a9df3.
Run bash check.sh with Lean 4.12.0. See linked replay for native builds.
Native assumptions are manually mapped, not a verified translation of C++.

Engine::openSequence decodes a fresh instance from a valid exclusive record.
Engine::reserveSequence increments once with successful write and flush before
Channel allocates TX. Engine::txFileInitiate copies that value to history before
enqueue. Assume serialized allocation through capture, correct provisioning,
no rollback after successful flush, stable namespace, full-width wire IDs,
and no other sender. Old pending work disappears on restart. Each visible
reservation in Past is counted at allocation, conservatively including queued
work. A torn adjacent update either refuses or decodes to an endpoint.
Progress.lean proves separation by induction on post-restart queues. Its
progress theorem concerns allocation at the first healthy opportunity before
exhaustion, with no intervening consumption. No scheduler fairness, disk
availability, peer cooperation or delivery is proved. Invalid storage and
exhaustion can permanently stop allocation. Clean runs may lose capacity
after a crash between reservation and publication.
Native tests exercise actual binaries. check_native.py independently decodes
all emitted packet IDs and each surviving file using the earlier probe.
It does not prove that all executions satisfy the manual mapping.

[Native suite and process harness](https://github.com/metalogiclabs/fprime/tree/28c5ceac4ba770ffdbcef1eefa72a8ea6151561a)
and [green replay](https://github.com/metalogiclabs/fprime/actions/runs/51926646751).

The complementary workflow extracts openSequence, reserveSequence,
txFileInitiate and the TX branch of findUnusedTransaction from the pinned
repair. CBMC 6.6.0 checks U32 arithmetic, full eight-byte reads, complements,
the input and steps of the XOR loop, seek/write/short-write/flush outcomes,
failure latch, successful reservation and sequence capture. The harness
re-quantifies over every U32 cursor after checking the reader. It assumes
successful file opening and abstracts OS, logging, available slots, initTxFile
and queue insertion. The numeric_limits template failed CBMC parsing, so
the extractor substitutes the exact U32 maximum. nullptr is modeled as 0.
Unsplit SAT comparisons of the whole decoder were slow. Instead nativeRead
proves the fold in Lean and CBMC checks the loop operations with ghost
instrumentation and unwinding assertions. The connection between the tools
is reviewed manually. Lean bit-vector proofs use Lean.ofReduceBool.
No machine-checked whole-program translation, actual filesystem durability
proof, or guarantee of eventual network completion is claimed.

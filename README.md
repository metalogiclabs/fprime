# Visible transaction IDs across restart
Standalone proof branch for nasa/fprime#6677. Do not merge into flight software.
Run bash check.sh with Lean 4.19.0 and Python 3 (assertions enabled).

After any restart, exclude an identity for a transaction exactly when some
compatible pre-restart history exposed that identity for a different transaction.
A retransmission remains possible when the prior owner is unambiguous.
If all future transactions are new, exclude the union of possibly exposed IDs.

Visibility begins at the first externally observable transmission. K includes
the full receiver namespace. T is true logical transaction identity, not a reused
number. H ranges over reachable prefixes at any crash cut. S contains all recovery
information, including external evidence. Future includes all possible later
exposures, not only the first request. The model assumes every compatible prefix
can be followed by every future admitted from S. Apply at every restart.
The order is inclusion of possible exposures. Safety alone allows refusal.
This is a semantic bound, not an algorithm for enumerating physical histories.

derive.py searches finite policies and shortest predictors over supplied features.
Visibility.lean independently formalizes the inferred rule for arbitrary types.
audit.py checks the equivalence via a different finite relation encoding.
Same author. No native refinement or liveness claim. A durable upper bound
covering each ID before exposure suffices for fresh allocations. Range reservation
can therefore skip unused IDs. No claim that this mechanism is necessary.
See https://github.com/metalogiclabs/fprime/pull/1 for separate native evidence.

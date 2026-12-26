set -eo pipefail
export LEAN_PATH=.
(lean -o Minimum.olean Minimum.lean && lean -o Visibility.olean Visibility.lean && lean Progress.lean) | tee proof.log
! grep -q sorryAx proof.log

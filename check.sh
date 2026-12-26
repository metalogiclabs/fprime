set -euo pipefail
lean --version
lean -DwarningAsError=true Visibility.lean | tee /tmp/visible-axioms.log
test "$(grep -c 'does not depend on any axioms' /tmp/visible-axioms.log)" = 4
python3 derive.py
python3 audit.py

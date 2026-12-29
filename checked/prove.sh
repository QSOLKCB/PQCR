# Run from the repository root with the prepared tools on PATH.
set -euo pipefail
gnatprove --version
gnatprove -P checked/checked.gpr -u archive_policy.adb --mode=all --level=1 \
  --report=all --checks-as-errors=on --warnings=error -j2
report=checked/obj/gnatprove/gnatprove.out
cat "$report"
# Guard against an accidentally empty proof or a flow-only invocation.
grep -Eq '^Functional Contracts +[1-9]' "$report"
grep -F '8 subprograms and packages out of 8 analyzed' "$report"

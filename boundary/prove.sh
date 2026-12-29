# From the checkout root, with the tools from checked/prepare.sh on PATH.
set -euo pipefail
mkdir -p boundary/obj
echo PQCR205-BEGIN
gnat --version
gprbuild --version
gnatprove --version
sha256sum boundary/admission.ads boundary/admission.adb boundary/boundary.gpr boundary/prove.sh checked/prepare.sh
gnatprove -P boundary/boundary.gpr -u admission.adb --mode=all --level=1 \
  --report=all --checks-as-errors=on --warnings=error -j2
report=boundary/obj/gnatprove/gnatprove.out
cat "$report"
echo PQCR205-END
grep -Eq '^Functional Contracts +[1-9]' "$report"
grep -Eq '^Total +[1-9].* +\. +\. *$' "$report"
grep -F 'in unit admission, 15 subprograms and packages out of 15 analyzed' "$report"

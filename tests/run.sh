#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.."
PY="python3 scripts/check_bill.py"
F=tests/fixtures
OUT="$(mktemp -d)"
fail=0
expect() { if grep -qF -- "$3" <<<"$2"; then echo "ok   $1"; else echo "FAIL $1: missing '$3'"; fail=1; fi; }
refute() { if grep -qF -- "$3" <<<"$2"; then echo "FAIL $1: should not contain '$3'"; fail=1; else echo "ok   $1"; fi; }

# clean bill: no mismatch (180 units protected x 13.01 = 2341.80, fixed 3 kW x 300 = 900, lines sum to 4001.92)
out=$($PY --bill $F/clean.json)
expect clean-result "$out" "RESULT: NO DISCREPANCIES FOUND"
refute clean-no-mismatch "$out" "[MISMATCH]"
expect clean-notice "$out" "This is a helper, not professional advice."
expect clean-gst-unverified "$out" "gst not recomputed"

# same clean bill against an unverified tariff table: must say UNVERIFIED RULE with that source
out=$($PY --bill $F/clean.json --tariffs $F/tariffs_unverified.json)
expect unverified-table "$out" "UNVERIFIED RULE: check https://example.com/tariff-test"

# units do not match readings, energy wrong, sum wrong, double month
out=$($PY --bill $F/bad_units.json --letter "$OUT/l.txt")
expect units "$out" "Units billed (250) do not match readings: (1,200 - 1,000) x MF 1 = 200 units."
expect energy "$out" "table gives Rs 5,782 for 200 units at Rs 28.91/kWh"
expect sum "$out" "add up to Rs 10,325"
expect double "$out" "Billing month 2026-10 appears twice"
expect dup-history "$out" "History lists 2026-08 twice"
expect count "$out" "RESULT: 5 DISCREPANCIES FOUND"
letter=$(cat "$OUT/l.txt")
expect letter-exact "$letter" "Units billed (250) do not match readings"
expect letter-to "$letter" "Cc: NEPRA Consumer Complaints"

# protected claimed above 200 units
out=$($PY --bill $F/bad_protected.json)
expect protected "$out" "marked protected but 250 units is above the 200-unit limit"
expect prot-energy "$out" "table gives Rs 8,275 for 250 units at Rs 33.1/kWh"
expect prot-fixed "$out" "Fixed charges billed Rs 900, table gives Rs 1,050"

# net metering credit missing
out=$($PY --bill $F/bad_netmeter.json --lang roman --letter "$OUT/n.txt")
expect nm-missing "$out" "120 units export hue lekin export credit nazar nahin aata"
expect nm-roman-notice "$out" "Yeh sirf madadgar tool hai"
expect nm-letter-roman "$(cat $OUT/n.txt)" "Bakhidmat: SDO / XEN"
out=$($PY --bill $F/bad_netmeter.json --lang ur --letter "$OUT/u.txt")
expect nm-urdu "$out" "ایکسپورٹ"
expect nm-letter-urdu "$(cat $OUT/u.txt)" "بخدمت"
# wrong credit needs a buyback rate; without it the rule is UNVERIFIED and not computed
out=$($PY --bill $F/nm_wrong_credit.json)
refute nm-wrong-skipped "$out" "export credit is Rs"
expect nm-buyback-unverified "$out" "export buyback rate not in table"
out=$($PY --bill $F/nm_wrong_credit.json --buyback-rate 10)
expect nm-wrong "$out" "export credit is Rs 500 but 100 units x Rs 10 = Rs 1,000"

# incremental method gives a different expectation (flags the clean bill? 180 units: 100x10.54+80x13.01 = 2094.8)
out=$($PY --bill $F/clean.json --method incremental)
expect incremental "$out" "table gives Rs 2,094.8 for 180 units"

# unknown category is reported, not guessed
sed 's/A-1(a)/C-1(b)/' $F/clean.json > "$OUT/c1.json"
out=$($PY --bill "$OUT/c1.json")
expect category "$out" "Tariff category C-1(b) is not in the table"

# bad input fails
$PY --bill /nonexistent.json >/dev/null 2>&1 && { echo "FAIL bad input accepted"; fail=1; } || echo "ok   bad-input rejected"

[ $fail -eq 0 ] && echo "ALL PASS" || { echo "FAILED"; exit 1; }

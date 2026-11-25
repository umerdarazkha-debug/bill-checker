---
name: bill-checker
description: Check a Pakistani electricity bill (LESCO, IESCO, MEPCO, FESCO, K-Electric and other DISCOs, including solar net-metering bills) for errors. Claude reads the bill photo or PDF into bill.json. A script recomputes units from the meter readings, recomputes energy and fixed charges from the slab table, checks protected or unprotected status, the sum of the charge lines, double-billed months and missing or wrong net-metering export credit, then drafts a complaint letter to the DISCO with a copy to NEPRA in English, Roman Urdu or Urdu. Rules without an official source print UNVERIFIED RULE. Use when the user says "is my bill correct", "bijli ka bill check karo", "bill zyada aaya", "units zyada lagaye", "net metering credit nahi aaya", "write complaint to LESCO/NEPRA".
---

# Electricity bill checker

Output language: `--lang en|roman|ur`. Always print: "This is a helper, not professional advice. Check the figures before you act."

## Steps

1. Get the bill photo or PDF. Ask for the previous 1 to 3 bills too if the user has them (for the double-billing check).
2. Read the image with the Read tool. Write `bill.json` in the shape in `references/bill-shape.md`. Copy numbers exactly. Leave a field out if you cannot read it. Say so if the photo is blurry.
3. Run from the skill folder:
   ```bash
   python3 scripts/check_bill.py --bill bill.json --lang en --letter complaint.txt
   ```
   Options: `--tariffs FILE`, `--method whole|incremental` (see below), `--buyback-rate RS_PER_KWH` (net metering, from the user's agreement or the current NEPRA rule), `--json`.
4. Show the user each `[MISMATCH]` and `[CHECK]` line, then the `UNVERIFIED RULE` lines. Explain in plain words.
5. If there are discrepancies, give the letter (`complaint.txt`). Fill the `[Name]`, `[Phone]`, `[Address]` placeholders with the user. Do not invent facts. Remove the drafting note at the end before sending. Tell the user to submit it at their DISCO's complaint office or portal first, and to go to NEPRA's consumer complaint route if the DISCO does not answer. Do not submit anything for them.
6. Pay the undisputed part on time if the DISCO allows it. Say this is a general tip and to check with the DISCO.

## What is checked

- Units billed against (present - previous) x multiplying factor. Present below previous.
- Peak plus off-peak against total units.
- Energy charges against the A-1 residential slab table (protected, unprotected, lifeline).
- Protected status against the 200-unit limit. Fixed charges against sanctioned load.
- Sum of charge lines plus arrears against the total payable.
- Same billing month twice (current vs history, or inside history).
- Net metering: exported units with no credit, wrong credit (needs a buyback rate), billed units that match neither import nor import minus export, import units against readings.

## Facts and limits

- `references/tariffs.json` holds the slab table (S.R.O. 279(I)/2026, read from the IESCO tariff guide, checked 2026-11-26). Update steps: `references/update-tariffs.md`.
- NOT verified (the script prints UNVERIFIED RULE): slab method (all units at the slab rate vs incremental), the exact protected test (6-month history), GST, electricity duty, TV fee, FPA/QTA, net-metering buyback rate and billing regime. The script does not recompute GST, duty, TV fee or FPA/QTA.
- Only tariff A-1 residential non-ToU is in the table. Other categories (commercial, industrial, ToU) are reported as "not in the table".
- K-Electric and other DISCOs may differ in details. Check the user's own DISCO page.
- Tolerance is Rs 1.

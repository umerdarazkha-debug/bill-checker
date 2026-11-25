# How to update the tariff table

1. Open your DISCO's official tariff page (for example the IESCO "Tariff Guide" page, or your DISCO's own tariff page) and the latest NEPRA-notified S.R.O. on nepra.org.pk.
2. Copy the A-1 residential slab table (protected, unprotected, lifeline) into `references/tariffs.json` under a new table or by editing the existing one. Keep the same keys: `from`, `to`, `rate` (Rs/kWh), `fixed_per_kw` (Rs/kW/month).
3. Set `effective`, `sro`, `source_url`, `checked` (today's date). Set `verified: true` only if you read the numbers yourself on the official page.
4. For GST, electricity duty, TV fee, FPA/QTA and net-metering buyback: add a number under `value` only with an official source URL. Leave `value: null` and `verified: false` otherwise. The script never recomputes a rule with no value.
5. Run `bash tests/run.sh`. Tests use `tests/fixtures/tariffs_test.json` and the real file for the clean bill.
6. To use another file for one run: `--tariffs path/to/tariffs.json`.
If a table has `"verified": false`, every computed charge is printed with "UNVERIFIED RULE".

# bill.json shape (Claude writes this after reading the bill photo or PDF)

Copy numbers exactly as printed. Leave a key out if the bill does not show it. Do not use real consumer names in files you share.

```json
{
  "disco": "LESCO",
  "reference_no": "00 00000 0000000",
  "consumer_name": "Demo Consumer",
  "tariff_category": "A-1(a)",
  "protected_status": "protected | unprotected | lifeline | unknown",
  "sanctioned_load_kw": 3,
  "billing_month": "2026-10",
  "multiplying_factor": 1,
  "previous_reading": 1000,
  "present_reading": 1180,
  "units_billed": 180,
  "units_peak": null,
  "units_offpeak": null,
  "net_metering": {
    "import_units": 300, "export_units": 120,
    "export_credit_amount": 0, "units_carried_forward": 0,
    "units_billed": 300
  },
  "charges": [
    {"name": "energy", "amount": 2341.80},
    {"name": "fixed", "amount": 900},
    {"name": "fpa", "amount": 120},
    {"name": "qta", "amount": 0},
    {"name": "fc_surcharge", "amount": 0},
    {"name": "electricity_duty", "amount": 0},
    {"name": "gst", "amount": 605.12},
    {"name": "tv_fee", "amount": 35},
    {"name": "export_credit", "amount": -500}
  ],
  "arrears": 0,
  "total_payable": 4001.92,
  "history": [{"billing_month": "2026-09", "units": 170, "amount": 3800, "reference_no": "same as above"}]
}
```

- `charges[].name`: energy, fixed, fpa, qta, fc_surcharge, electricity_duty, gst, tv_fee, export_credit (negative), other.
- `total_payable` is the amount due by the due date (current charges plus arrears).
- `history` is the list of earlier bills the customer holds (optional). Used to find a month billed twice.
- `net_metering` only for solar customers. `export_credit_amount` is the positive credit printed on the bill.

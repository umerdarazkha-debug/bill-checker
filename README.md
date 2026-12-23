# bill-checker

Checks a Pakistani electricity bill and drafts a complaint letter to the DISCO (copy to NEPRA). Supports solar net-metering bills. Output in English, Roman Urdu or Urdu script.

## Install
Copy this folder to `~/.claude/skills/bill-checker`. The script uses only the Python standard library (3.9 or newer).

## Use
Ask Claude: "Check this bill" and share the photo. Claude reads it into `bill.json` (shape in `references/bill-shape.md`), then runs `scripts/check_bill.py`.

## Tariffs
`references/tariffs.json` has the residential slab table with source URL and date. Rules that were not confirmed from an official page are marked `verified: false` and printed as UNVERIFIED RULE. How to update: `references/update-tariffs.md`.

## Tests
`bash tests/run.sh` (offline, fake bills).

## Limits
Residential A-1 only. GST, duty, TV fee and FPA/QTA are not recomputed. This is a helper, not professional advice. Check the figures before you act.

## Install

```bash
git clone https://github.com/umerdarazkha-debug/bill-checker ~/.claude/skills/bill-checker
```

## Who made this

Built by [Umer Daraz Khan](https://umerdarazkha-debug.github.io/), an SEO and AI search consultant. More free tools are on [my site](https://umerdarazkha-debug.github.io/#tools).

## License

MIT

"""Check a Pakistani electricity bill (read into bill.json) against the tariff table.

Usage:
  python3 scripts/check_bill.py --bill bill.json [--tariffs references/tariffs.json]
      [--lang en|roman|ur] [--letter letter.txt] [--method whole|incremental]
      [--buyback-rate 0.0] [--json]
Stdlib only. Works with python 3.9+.
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
NOTICE = {"en": "This is a helper, not professional advice. Check the figures before you act.",
          "roman": "Yeh sirf madadgar tool hai, professional mashwara nahin. Amal se pehle hisaab khud check karein.",
          "ur": "یہ صرف مددگار ٹول ہے، پیشہ ورانہ مشورہ نہیں۔ عمل سے پہلے حساب خود چیک کریں۔"}
TOL = 1.0  # rupees

T = {  # finding templates: en / roman / ur
 "units_mismatch": {
  "en": "Units billed ({billed}) do not match readings: ({present} - {previous}) x MF {mf} = {expected} units.",
  "roman": "Bill mein units ({billed}) reading se mel nahin khate: ({present} - {previous}) x MF {mf} = {expected} units.",
  "ur": "بل میں یونٹس ({billed}) ریڈنگ سے مطابقت نہیں رکھتے: ({present} - {previous}) x MF {mf} = {expected} یونٹس۔"},
 "reading_backwards": {
  "en": "Present reading {present} is lower than previous reading {previous}. Ask for the meter change or reset record.",
  "roman": "Maujooda reading {present} pichli reading {previous} se kam hai. Meter tabdeel/reset ka record maangein.",
  "ur": "موجودہ ریڈنگ {present} پچھلی ریڈنگ {previous} سے کم ہے۔ میٹر تبدیلی یا ری سیٹ کا ریکارڈ مانگیں۔"},
 "peak_sum": {
  "en": "Peak ({peak}) + off-peak ({off}) = {sum} units, but total billed is {billed}.",
  "roman": "Peak ({peak}) + off-peak ({off}) = {sum} units, lekin bill mein total {billed} hai.",
  "ur": "پیک ({peak}) + آف پیک ({off}) = {sum} یونٹس، مگر بل میں کل {billed} ہیں۔"},
 "energy_mismatch": {
  "en": "Energy charges billed Rs {billed}, table gives Rs {expected} for {units} units at Rs {rate}/kWh ({status}, {slab}). Difference Rs {diff}.",
  "roman": "Bill mein energy charges Rs {billed} hain, table ke mutabiq {units} units par Rs {expected} bantay hain (Rs {rate}/kWh, {status}, {slab}). Farq Rs {diff}.",
  "ur": "بل میں انرجی چارجز Rs {billed} ہیں، ٹیبل کے مطابق {units} یونٹس پر Rs {expected} بنتے ہیں (Rs {rate}/kWh، {status}، {slab})۔ فرق Rs {diff}۔"},
 "protected_wrong": {
  "en": "Bill is marked protected but {units} units is above the {limit}-unit limit. Protected status and rates should not apply.",
  "roman": "Bill par protected likha hai lekin {units} units {limit}-unit hadd se zyada hain. Protected status aur rates lagoo nahin hone chahiye.",
  "ur": "بل پر پروٹیکٹڈ لکھا ہے مگر {units} یونٹس {limit} یونٹ کی حد سے زیادہ ہیں۔ پروٹیکٹڈ درجہ اور ریٹ لاگو نہیں ہونے چاہییں۔"},
 "unprotected_wrong": {
  "en": "Bill is marked unprotected but {units} units is within the {limit}-unit limit. Check whether the consumer should be protected (the 6-month history rule is UNVERIFIED).",
  "roman": "Bill par unprotected likha hai lekin {units} units {limit}-unit hadd ke andar hain. Dekhein ke consumer protected hona chahiye ya nahin (6 mahine ka usool UNVERIFIED hai).",
  "ur": "بل پر ان پروٹیکٹڈ لکھا ہے مگر {units} یونٹس {limit} یونٹ کی حد کے اندر ہیں۔ دیکھیں کہ کیا صارف پروٹیکٹڈ ہونا چاہیے (6 ماہ کا اصول UNVERIFIED ہے)۔"},
 "lifeline_wrong": {
  "en": "Bill is marked lifeline but {units} units is above 100. Lifeline does not apply.",
  "roman": "Bill par lifeline likha hai lekin {units} units 100 se zyada hain. Lifeline lagoo nahin.",
  "ur": "بل پر لائف لائن لکھا ہے مگر {units} یونٹس 100 سے زیادہ ہیں۔ لائف لائن لاگو نہیں۔"},
 "fixed_mismatch": {
  "en": "Fixed charges billed Rs {billed}, table gives Rs {expected} ({load} kW x Rs {rate}/kW).",
  "roman": "Bill mein fixed charges Rs {billed} hain, table ke mutabiq Rs {expected} ({load} kW x Rs {rate}/kW).",
  "ur": "بل میں فکسڈ چارجز Rs {billed} ہیں، ٹیبل کے مطابق Rs {expected} ({load} kW x Rs {rate}/kW)۔"},
 "sum_mismatch": {
  "en": "The charge lines add up to Rs {sum} (plus arrears Rs {arrears} = Rs {expected}) but the bill asks for Rs {billed}.",
  "roman": "Charges ka jama Rs {sum} hai (arrears Rs {arrears} mila kar Rs {expected}) lekin bill Rs {billed} maang raha hai.",
  "ur": "چارجز کا مجموعہ Rs {sum} ہے (بقایا Rs {arrears} ملا کر Rs {expected}) مگر بل Rs {billed} مانگ رہا ہے۔"},
 "double_month": {
  "en": "Billing month {month} appears twice (current bill and history). Possible double billing.",
  "roman": "Billing month {month} do dafa aaya hai (maujooda bill aur history). Dohra bill ho sakta hai.",
  "ur": "بلنگ مہینہ {month} دو بار آیا ہے (موجودہ بل اور ہسٹری)۔ دہرا بل ہو سکتا ہے۔"},
 "double_history": {
  "en": "History lists {month} twice. Possible duplicate bill.",
  "roman": "History mein {month} do dafa hai. Dohra bill ho sakta hai.",
  "ur": "ہسٹری میں {month} دو بار ہے۔ دہرا بل ہو سکتا ہے۔"},
 "export_missing": {
  "en": "Net metering: {export} units were exported but no export credit appears (credit Rs {credit}, units carried forward {cf}).",
  "roman": "Net metering: {export} units export hue lekin export credit nazar nahin aata (credit Rs {credit}, carry forward units {cf}).",
  "ur": "نیٹ میٹرنگ: {export} یونٹس ایکسپورٹ ہوئے مگر ایکسپورٹ کریڈٹ نظر نہیں آتا (کریڈٹ Rs {credit}، آگے بڑھائے گئے یونٹس {cf})۔"},
 "export_wrong": {
  "en": "Net metering: export credit is Rs {credit} but {export} units x Rs {rate} = Rs {expected}.",
  "roman": "Net metering: export credit Rs {credit} hai lekin {export} units x Rs {rate} = Rs {expected} banta hai.",
  "ur": "نیٹ میٹرنگ: ایکسپورٹ کریڈٹ Rs {credit} ہے مگر {export} یونٹس x Rs {rate} = Rs {expected} بنتا ہے۔"},
 "nm_units": {
  "en": "Net metering: units billed {billed} equals neither import ({imp}) nor import minus export ({net}).",
  "roman": "Net metering: bill ke units {billed} na import ({imp}) ke barabar hain na import minus export ({net}) ke.",
  "ur": "نیٹ میٹرنگ: بل کے یونٹس {billed} نہ امپورٹ ({imp}) کے برابر ہیں نہ امپورٹ منفی ایکسپورٹ ({net}) کے۔"},
 "nm_import": {
  "en": "Net metering: import units {imp} differ from reading difference {expected}.",
  "roman": "Net metering: import units {imp} reading ke farq {expected} se mukhtalif hain.",
  "ur": "نیٹ میٹرنگ: امپورٹ یونٹس {imp} ریڈنگ کے فرق {expected} سے مختلف ہیں۔"},
 "category_unknown": {
  "en": "Tariff category {cat} is not in the table. Energy and fixed charges were not recomputed.",
  "roman": "Tariff category {cat} table mein nahin. Energy aur fixed charges dobara nahin nikale gaye.",
  "ur": "ٹیرف کیٹیگری {cat} ٹیبل میں نہیں۔ انرجی اور فکسڈ چارجز دوبارہ نہیں نکالے گئے۔"},
 "missing_field": {
  "en": "Field {field} is missing from bill.json, so that check was skipped.",
  "roman": "bill.json mein {field} maujood nahin, is liye woh check nahin hua.",
  "ur": "bill.json میں {field} موجود نہیں، اس لیے وہ چیک نہیں ہوا۔"},
}
UNV = {"en": "UNVERIFIED RULE: check {src}", "roman": "UNVERIFIED RULE: check {src}", "ur": "UNVERIFIED RULE: check {src}"}
SEV = {"ERROR": "MISMATCH", "WARN": "CHECK", "INFO": "NOTE"}


def f2(x):
    return f"{x:,.2f}".rstrip("0").rstrip(".") if abs(x - round(x)) > 1e-9 else f"{int(round(x)):,}"


def slab_for(table, units):
    for s in table:
        if s["from"] <= units <= s["to"] or (units < 1 and s["from"] == 1):
            return s
    return table[-1]


def energy_expected(table, units, method):
    if method == "whole":
        s = slab_for(table, units)
        return round(units * s["rate"], 2), s
    total, left, prev_to = 0.0, units, 0
    for s in table:
        n = min(left, s["to"] - prev_to)
        if n <= 0:
            break
        total += n * s["rate"]
        left -= n
        prev_to = s["to"]
    return round(total, 2), slab_for(table, units)


def check(bill, tariffs, method=None, buyback=None):
    finds, unverified = [], []
    rules = tariffs.get("rules", {})
    method = method or ("whole" if rules.get("slab_method", {}).get("value", "whole_consumption_at_slab_rate").startswith("whole") else "incremental")

    def add(code, sev, unv=None, **p):
        finds.append({"code": code, "severity": sev, "params": p, "unverified": unv})
        if unv and unv not in unverified:
            unverified.append(unv)

    def need(k):
        if bill.get(k) is None:
            add("missing_field", "INFO", field=k)
            return False
        return True

    mf = bill.get("multiplying_factor") or 1
    units = bill.get("units_billed")
    # 1. readings
    if all(bill.get(k) is not None for k in ("previous_reading", "present_reading")):
        prev, pres = bill["previous_reading"], bill["present_reading"]
        if pres < prev:
            add("reading_backwards", "ERROR", present=f2(pres), previous=f2(prev))
        elif units is not None:
            exp = (pres - prev) * mf
            if abs(exp - units) > 0.5:
                add("units_mismatch", "ERROR", billed=f2(units), present=f2(pres), previous=f2(prev), mf=f2(mf), expected=f2(exp))
        expected_units = (pres - prev) * mf if pres >= prev else None
    else:
        need("previous_reading"); need("present_reading")
        expected_units = None
    # 2. peak/offpeak
    if bill.get("units_peak") is not None and bill.get("units_offpeak") is not None and units is not None:
        s = bill["units_peak"] + bill["units_offpeak"]
        if abs(s - units) > 0.5:
            add("peak_sum", "ERROR", peak=f2(bill["units_peak"]), off=f2(bill["units_offpeak"]), sum=f2(s), billed=f2(units))
    # 3. energy + protected + fixed
    cat = str(bill.get("tariff_category", ""))
    table_name = "A-1 residential non-ToU"
    tbl = tariffs.get("tables", {}).get(table_name)
    status = str(bill.get("protected_status", "unknown")).lower()
    charges = {}
    for c in bill.get("charges", []):
        charges[c["name"]] = charges.get(c["name"], 0.0) + float(c["amount"])
    is_a1 = cat.upper().replace(" ", "").startswith("A-1") and not bill.get("units_peak")
    if tbl and is_a1 and units is not None:
        t_unv = None if tbl.get("verified") else f"{tbl.get('source_url') or 'NEPRA / DISCO tariff page'} (tariff table)"
        thr = rules.get("protected_threshold_units", {}).get("value", 200)
        thr_unv = None if rules.get("protected_threshold_units", {}).get("verified") else rules.get("protected_threshold_units", {}).get("source_url", "NEPRA")
        if status == "protected" and units > thr:
            add("protected_wrong", "ERROR", unv=thr_unv, units=f2(units), limit=thr)
        if status == "unprotected" and units <= thr:
            add("unprotected_wrong", "WARN", unv=thr_unv or "NEPRA (6-month protected rule)", units=f2(units), limit=thr)
        if status == "lifeline" and units > 100:
            add("lifeline_wrong", "ERROR", unv=thr_unv, units=f2(units))
        key = status if status in ("protected", "unprotected", "lifeline") else "unprotected"
        if status == "protected" and units > thr:
            key = "unprotected"
        if status == "lifeline" and units > 100:
            key = "unprotected"
        table = tbl[key]
        m_unv = None if rules.get("slab_method", {}).get("verified") else rules.get("slab_method", {}).get("source_url", "tariff page")
        use_units = units
        if expected_units is not None and abs(expected_units - units) > 0.5:
            use_units = units  # compare billed energy to billed units; units error is reported separately
        exp_e, slab = energy_expected(table, use_units, method)
        if "energy" in charges and exp_e is not None:
            diff = round(charges["energy"] - exp_e, 2)
            if abs(diff) > TOL:
                add("energy_mismatch", "ERROR", unv=t_unv or m_unv, billed=f2(charges["energy"]), expected=f2(exp_e), units=f2(use_units),
                    rate=f2(slab["rate"]), status=key, slab=f"slab {slab['from']}-{slab['to'] if slab['to'] < 10**7 else 'above'}", diff=f2(diff))
            elif t_unv or m_unv:
                unverified.append(t_unv or m_unv)
        else:
            need("charges.energy") if "energy" not in charges else None
        # also check energy against the readings-derived units
        if expected_units is not None and abs(expected_units - units) > 0.5 and "energy" in charges:
            e2, s2 = energy_expected(table, expected_units, method)
            if abs(charges["energy"] - e2) > TOL:
                add("energy_mismatch", "ERROR", unv=t_unv or m_unv, billed=f2(charges["energy"]), expected=f2(e2), units=f2(expected_units),
                    rate=f2(s2["rate"]), status=key + ", units from readings", slab=f"slab {s2['from']}-{s2['to'] if s2['to'] < 10**7 else 'above'}", diff=f2(round(charges['energy'] - e2, 2)))
        # fixed
        load = bill.get("sanctioned_load_kw")
        if "fixed" in charges and load:
            fx = slab_for(table, units)["fixed_per_kw"]
            exp_f = round(fx * load, 2)
            if abs(charges["fixed"] - exp_f) > TOL:
                add("fixed_mismatch", "ERROR", unv=t_unv, billed=f2(charges["fixed"]), expected=f2(exp_f), load=f2(load), rate=f2(fx))
    elif units is not None and not (tbl and is_a1):
        add("category_unknown", "INFO", cat=cat or "(none)")
    # 4. sum of lines
    if charges and bill.get("total_payable") is not None:
        s = round(sum(charges.values()), 2)
        arrears = float(bill.get("arrears") or 0)
        expd = round(s + arrears, 2)
        if abs(expd - bill["total_payable"]) > TOL:
            add("sum_mismatch", "ERROR", sum=f2(s), arrears=f2(arrears), expected=f2(expd), billed=f2(bill["total_payable"]))
    # 5. double billing
    months = [h.get("billing_month") for h in bill.get("history", [])]
    cm = bill.get("billing_month")
    if cm and cm in months:
        add("double_month", "ERROR", month=cm)
    seen = set()
    for m in months:
        if m in seen:
            add("double_history", "WARN", month=m)
        seen.add(m)
    # 6. net metering
    nm = bill.get("net_metering")
    if nm:
        exp_n, imp = nm.get("export_units", 0) or 0, nm.get("import_units")
        credit = abs(float(nm.get("export_credit_amount") or 0)) or abs(charges.get("export_credit", 0.0))
        cf = nm.get("units_carried_forward") or 0
        if exp_n > 0 and credit == 0 and cf == 0:
            add("export_missing", "ERROR", unv="NEPRA net-metering rules (regime not verified)", export=f2(exp_n), credit=f2(credit), cf=f2(cf))
        rate = buyback if buyback is not None else rules.get("net_metering_buyback_rate", {}).get("value")
        if credit and exp_n > 0:
            if rate is None:
                unverified.append(rules.get("net_metering_buyback_rate", {}).get("source_url", "NEPRA") + " (export buyback rate not in table; pass --buyback-rate)")
            else:
                e = round(exp_n * rate, 2)
                if abs(e - credit) > TOL:
                    add("export_wrong", "ERROR", credit=f2(credit), export=f2(exp_n), rate=f2(rate), expected=f2(e))
        ub = nm.get("units_billed", units)
        if imp is not None and ub is not None and exp_n:
            if abs(ub - imp) > 0.5 and abs(ub - max(imp - exp_n, 0)) > 0.5:
                add("nm_units", "ERROR", billed=f2(ub), imp=f2(imp), net=f2(max(imp - exp_n, 0)))
        if imp is not None and expected_units is not None and abs(imp - expected_units) > 0.5:
            add("nm_import", "ERROR", imp=f2(imp), expected=f2(expected_units))
    # unverified rules we did not compute (always listed)
    for k in ("gst", "electricity_duty", "tv_fee", "fpa_qta"):
        r = rules.get(k, {})
        if r.get("value") is None and r.get("verified") is False and any(n in charges for n in {"gst": ["gst"], "electricity_duty": ["electricity_duty"], "tv_fee": ["tv_fee"], "fpa_qta": ["fpa", "qta"]}[k]):
            unverified.append(f"{r.get('source_url') or 'official page'} ({k.replace('_', ' ')} not recomputed)")
    return finds, sorted(set(unverified))


def render(f, lang):
    t = T[f["code"]][lang].format(**f["params"])
    return t


def letter(bill, finds, lang, unverified):
    errs = [f for f in finds if f["severity"] in ("ERROR", "WARN")]
    ref, month, disco = bill.get("reference_no", "[reference no.]"), bill.get("billing_month", "[month]"), bill.get("disco", "[DISCO]")
    items = "\n".join(f"{i}. {render(f, lang)}" for i, f in enumerate(errs, 1)) or "-"
    if lang == "ur":
        txt = (f"بخدمت: ایس ڈی او / ایکسین، {disco}\nنقل: نیپرا (NEPRA) صارف شکایات\n\n"
               f"موضوع: بل کی درستگی کی درخواست، ریفرنس نمبر {ref}، بلنگ مہینہ {month}\n\nمحترم جناب،\n\n"
               f"میں نے اپنے بل کی جانچ کی ہے اور مندرجہ ذیل فرق پائے ہیں:\n\n{items}\n\n"
               "براہ کرم بل کی تصحیح کریں، میٹر ریڈنگ اور حساب کی تفصیل فراہم کریں، اور درست بل جاری کریں۔ "
               "درستگی تک مجھ سے اس متنازعہ رقم کی وصولی روکی جائے۔\n\nشکریہ\n[نام]\n[فون نمبر]\n[پتہ]\n")
    elif lang == "roman":
        txt = (f"Bakhidmat: SDO / XEN, {disco}\nNaqal: NEPRA Consumer Complaints\n\n"
               f"Mauzu: Bill ki durustgi ki darkhwast, reference no. {ref}, billing month {month}\n\nMuhtaram janab,\n\n"
               f"Maine apne bill ki jaanch ki hai aur yeh farq paaye hain:\n\n{items}\n\n"
               "Meherbani karke bill durust karein, meter reading aur hisaab ki tafseel dein, aur sahi bill jari karein. "
               "Durustgi tak is mutanaza raqam ki wasooli rok di jaye.\n\nShukriya\n[Naam]\n[Phone]\n[Pata]\n")
    else:
        txt = (f"To: SDO / XEN, {disco}\nCc: NEPRA Consumer Complaints\n\n"
               f"Subject: Request to correct bill, reference no. {ref}, billing month {month}\n\nDear Sir or Madam,\n\n"
               f"I checked my bill and found these discrepancies:\n\n{items}\n\n"
               "Please correct the bill, send the meter reading and calculation details, and issue a corrected bill. "
               "Please hold recovery of the disputed amount until the correction.\n\nThank you\n[Name]\n[Phone]\n[Address]\n")
    if unverified:
        txt += "\n(Drafting note, delete before sending: some figures rest on UNVERIFIED rules: " + "; ".join(unverified) + ")\n"
    txt += "\n" + NOTICE[lang] + "\n"
    return txt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bill", required=True)
    ap.add_argument("--tariffs", default=os.path.join(HERE, "..", "references", "tariffs.json"))
    ap.add_argument("--lang", default="en", choices=["en", "roman", "ur"])
    ap.add_argument("--letter")
    ap.add_argument("--method", choices=["whole", "incremental"])
    ap.add_argument("--buyback-rate", type=float)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        bill = json.load(open(a.bill, encoding="utf-8"))
        tariffs = json.load(open(a.tariffs, encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"Cannot read input: {e}")
    finds, unv = check(bill, tariffs, a.method, a.buyback_rate)
    real = [f for f in finds if f["severity"] in ("ERROR", "WARN")]
    if a.json:
        print(json.dumps({"findings": finds, "unverified": unv}, ensure_ascii=False, indent=1))
    else:
        print(f"Bill {bill.get('reference_no', '?')} / {bill.get('billing_month', '?')} / {bill.get('disco', '?')}")
        for f in finds:
            tag = SEV[f["severity"]]
            line = f"[{tag}] {render(f, a.lang)}"
            if f["unverified"]:
                line += "  " + UNV[a.lang].format(src=f["unverified"])
            print(line)
        print(f"RESULT: {len(real)} DISCREPANCIES FOUND" if real else "RESULT: NO DISCREPANCIES FOUND in the checks run")
        for u in unv:
            print("UNVERIFIED RULE: check " + u)
        print(NOTICE[a.lang])
    if a.letter:
        open(a.letter, "w", encoding="utf-8").write(letter(bill, finds, a.lang, unv))
        if not a.json:
            print("Letter written:", a.letter)


if __name__ == "__main__":
    main()

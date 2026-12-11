"""Makes fake Indian GST purchase invoices (PDF) + answer key (labels.json)."""
import json, os, random
from datetime import date, timedelta
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from validators import CHARS

random.seed(7)
MY_GSTIN = os.environ.get("MY_GSTIN", "27ABCDE1234F1Z0")
OUT_DIR = "../samples"
LABELS_PATH = "../eval/labels.json"


def make_gstin(first14):
    total = 0
    for i, ch in enumerate(first14):
        v = CHARS.index(ch) * (1 if i % 2 == 0 else 2)
        total += v // 36 + v % 36
    return first14 + CHARS[(36 - total % 36) % 36]


OTHER_BUYER = make_gstin("27QWERT4321A1Z")
VENDORS = [
    ("Sahyadri Packaging Pvt Ltd", "27PQRSX5678K1ZY", "Pune, Maharashtra"),
    ("Nandi Plastics & Pipes", "29LMNOP4321Q1Z0", "Bengaluru, Karnataka"),
    ("Kathiawar Fasteners LLP", "24ZXCVB9876M1ZZ", "Rajkot, Gujarat"),
]
ITEMS = ["PVC pipe 20mm", "Drip emitters", "Packing carton", "Hex bolts M8", "Label rolls", "Filter mesh"]
RATES = [5, 12, 18]


def fmt(x):
    return f"{x:,.2f}"


def build(i, vendor, inv_no, inv_date, taxable, rate, defect, dup_of=None):
    name, v_gstin, city = vendor
    same_state = v_gstin[:2] == MY_GSTIN[:2]
    tax = round(taxable * rate / 100, 2)
    cgst = sgst = igst = 0.0
    if same_state:
        cgst = sgst = round(tax / 2, 2)
    else:
        igst = tax
    buyer = MY_GSTIN
    printed_gstin = v_gstin
    if defect == "wrong_tax_split":          # same-state vendor charging IGST
        vendor = VENDORS[0]; name, v_gstin, city = vendor; printed_gstin = v_gstin
        cgst = sgst = 0.0; igst = tax
    if defect == "wrong_buyer":
        buyer = OTHER_BUYER
    if defect == "bad_gstin":                # flip last character -> checksum fails
        last = printed_gstin[-1]
        printed_gstin = printed_gstin[:-1] + ("A" if last != "A" else "B")
    total = round(taxable + cgst + sgst + igst, 2)
    if defect == "bad_total":
        total = round(total + random.choice([50, 120, 300, 475]), 2)
    return dict(vendor_name=name, vendor_gstin=printed_gstin, buyer_gstin=buyer,
                invoice_number=inv_no, invoice_date=inv_date.isoformat(),
                taxable_value=taxable, cgst=cgst, sgst=sgst, igst=igst,
                total_amount=total, city=city, rate=rate)


def draw(path, d, layout):
    c = canvas.Canvas(path, pagesize=A4)
    W, H = A4
    date_txt = date.fromisoformat(d["invoice_date"]).strftime("%d/%m/%Y")
    item = random.choice(ITEMS)
    if layout == 0:                       # classic, left aligned
        c.setFont("Helvetica-Bold", 18); c.drawString(40, H - 60, "TAX INVOICE")
        c.setFont("Helvetica-Bold", 12); c.drawString(40, H - 90, d["vendor_name"])
        c.setFont("Helvetica", 10)
        c.drawString(40, H - 105, d["city"]); c.drawString(40, H - 120, f"GSTIN: {d['vendor_gstin']}")
        c.drawString(350, H - 90, f"Invoice No: {d['invoice_number']}"); c.drawString(350, H - 105, f"Date: {date_txt}")
        c.drawString(40, H - 160, "Bill To:"); c.drawString(40, H - 175, "Demo Buyer Enterprises, Pune")
        c.drawString(40, H - 190, f"GSTIN: {d['buyer_gstin']}")
        y = H - 240
        c.drawString(40, y, "Description"); c.drawString(300, y, "Rate %"); c.drawString(450, y, "Amount (Rs.)")
        c.line(40, y - 5, 540, y - 5)
        c.drawString(40, y - 25, item); c.drawString(300, y - 25, str(d["rate"])); c.drawString(450, y - 25, fmt(d["taxable_value"]))
        y -= 80
        rows = [("Taxable value", d["taxable_value"])]
        if d["cgst"]: rows += [("CGST", d["cgst"]), ("SGST", d["sgst"])]
        if d["igst"]: rows += [("IGST", d["igst"])]
        rows += [("TOTAL", d["total_amount"])]
        for label, val in rows:
            c.drawString(350, y, label); c.drawRightString(540, y, fmt(val)); y -= 18
    elif layout == 1:                     # right aligned header, boxed
        c.setFont("Helvetica-Bold", 16); c.drawRightString(W - 40, H - 60, "Invoice")
        c.setFont("Helvetica", 10)
        c.drawRightString(W - 40, H - 80, f"No. {d['invoice_number']}"); c.drawRightString(W - 40, H - 95, f"Dated {date_txt}")
        c.setFont("Helvetica-Bold", 13); c.drawString(40, H - 60, d["vendor_name"])
        c.setFont("Helvetica", 10); c.drawString(40, H - 77, d["city"]); c.drawString(40, H - 92, f"GST No.: {d['vendor_gstin']}")
        c.rect(40, H - 190, 250, 60)
        c.drawString(48, H - 145, "Buyer GSTIN / UIN"); c.drawString(48, H - 162, d["buyer_gstin"])
        y = H - 250
        c.drawString(40, y, f"1. {item} @ {d['rate']}% GST"); c.drawRightString(540, y, fmt(d["taxable_value"]))
        y -= 60
        if d["cgst"]:
            c.drawString(300, y, f"Central GST {d['rate']/2}%"); c.drawRightString(540, y, fmt(d["cgst"])); y -= 16
            c.drawString(300, y, f"State GST {d['rate']/2}%"); c.drawRightString(540, y, fmt(d["sgst"])); y -= 16
        if d["igst"]:
            c.drawString(300, y, f"Integrated GST {d['rate']}%"); c.drawRightString(540, y, fmt(d["igst"])); y -= 16
        c.setFont("Helvetica-Bold", 11); c.drawString(300, y - 8, "Grand Total"); c.drawRightString(540, y - 8, f"Rs. {fmt(d['total_amount'])}")
    else:                                 # minimal, words-heavy
        c.setFont("Helvetica-Bold", 14); c.drawString(40, H - 60, d["vendor_name"].upper())
        c.setFont("Helvetica", 9)
        c.drawString(40, H - 75, f"{d['city']} | GSTIN {d['vendor_gstin']}")
        c.drawString(40, H - 110, f"Bill no {d['invoice_number']}    Bill date {date_txt}")
        c.drawString(40, H - 125, f"Customer GSTIN {d['buyer_gstin']}")
        y = H - 170
        c.drawString(40, y, f"{item}"); c.drawString(250, y, f"Taxable {fmt(d['taxable_value'])}")
        y -= 30
        parts = []
        if d["cgst"]: parts += [f"CGST {fmt(d['cgst'])}", f"SGST {fmt(d['sgst'])}"]
        if d["igst"]: parts += [f"IGST {fmt(d['igst'])}"]
        c.drawString(40, y, "   ".join(parts)); y -= 30
        c.setFont("Helvetica-Bold", 10); c.drawString(40, y, f"Net payable: Rs {fmt(d['total_amount'])}")
    c.save()


def main():
    os.makedirs(OUT_DIR, exist_ok=True); os.makedirs(os.path.dirname(LABELS_PATH), exist_ok=True)
    plan = ["clean"] * 12 + ["bad_total", "bad_total", "bad_gstin", "bad_gstin",
                             "wrong_tax_split", "wrong_buyer", "duplicate", "duplicate"]
    dup_sources = [1, 4]                       # duplicate the 2nd and 5th invoice
    made, labels = [], []
    for i, defect in enumerate(plan, start=1):
        if defect == "duplicate":
            src = made[dup_sources.pop(0)]
            d = dict(src); d["invoice_date"] = (date.fromisoformat(src["invoice_date"]) + timedelta(days=3)).isoformat()
        else:
            vendor = VENDORS[i % 3]
            inv_no = f"{random.choice(['INV','SB','TX'])}/26-27/{random.randint(100, 999)}"
            inv_date = date.today() - timedelta(days=random.randint(5, 80))
            taxable = float(random.randint(10, 400) * 100)
            d = build(i, vendor, inv_no, inv_date, taxable, random.choice(RATES), defect)
        made.append(d)
        fname = f"inv_{i:02d}.pdf"
        draw(os.path.join(OUT_DIR, fname), d, layout=i % 3)
        labels.append({"file": fname, "defect": defect,
                       "expected_status": "AUTO-APPROVE" if defect == "clean" else "NEEDS REVIEW",
                       "fields": {k: d[k] for k in ["vendor_name", "vendor_gstin", "buyer_gstin", "invoice_number",
                                                    "invoice_date", "taxable_value", "cgst", "sgst", "igst", "total_amount"]}})
    json.dump(labels, open(LABELS_PATH, "w"), indent=2)
    print(f"Made {len(labels)} invoices in {OUT_DIR} and answer key at {LABELS_PATH}")


if __name__ == "__main__":
    main()
    
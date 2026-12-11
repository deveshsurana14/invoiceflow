import re
from datetime import date, datetime
from schema import Invoice

CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
GSTIN_SHAPE = re.compile(r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")

def gstin_is_valid(gstin: str) -> bool:
    g = (gstin or "").strip().upper()
    if not GSTIN_SHAPE.match(g):
        return False
    total = 0
    for i, ch in enumerate(g[:14]):
        value = CHARS.index(ch) * (1 if i % 2 == 0 else 2)
        total += value // 36 + value % 36
    return g[14] == CHARS[(36 - total % 36) % 36]

def check_invoice(inv: Invoice, my_gstin: str, seen: set) -> list:
    issues = []
    cgst, sgst, igst = inv.cgst or 0, inv.sgst or 0, inv.igst or 0
    if not inv.invoice_number:
        issues.append("Invoice number missing")
    if not inv.vendor_gstin or not gstin_is_valid(inv.vendor_gstin):
        issues.append("Vendor GSTIN missing or invalid")
    if inv.buyer_gstin and inv.buyer_gstin.strip().upper() != my_gstin.upper():
        issues.append("Buyer GSTIN is not our company's GSTIN")
    if inv.taxable_value is None or inv.total_amount is None:
        issues.append("Taxable value or total missing")
    else:
        expected = inv.taxable_value + cgst + sgst + igst
        if abs(expected - inv.total_amount) > 2:   # Rs 2 round-off allowed
            issues.append(f"Amounts do not add up (calculated {expected:.2f}, printed {inv.total_amount:.2f})")
    if cgst and igst:
        issues.append("Both CGST and IGST present")
    if cgst != sgst:
        issues.append("CGST and SGST are not equal")
    if inv.vendor_gstin and len(inv.vendor_gstin) >= 2:
        same_state = inv.vendor_gstin[:2] == my_gstin[:2]
        if same_state and igst:
            issues.append("Same-state purchase but IGST charged")
        if not same_state and (cgst or sgst):
            issues.append("Other-state purchase but CGST/SGST charged")
    try:
        d = datetime.strptime(inv.invoice_date or "", "%Y-%m-%d").date()
        if d > date.today():
            issues.append("Invoice date is in the future")
    except ValueError:
        issues.append("Invoice date missing or unreadable")
    key = ((inv.vendor_gstin or "").upper(), (inv.invoice_number or "").upper())
    if key in seen:
        issues.append("Possible duplicate (same vendor GSTIN + invoice number)")
    return issues
    
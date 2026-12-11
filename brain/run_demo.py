import os, sys
from extract import extract_invoice
from validators import check_invoice

MY_GSTIN = os.environ["MY_GSTIN"]
seen = set()
for path in sys.argv[1:]:
    inv = extract_invoice(path)
    issues = check_invoice(inv, MY_GSTIN, seen)
    seen.add(((inv.vendor_gstin or "").upper(), (inv.invoice_number or "").upper()))
    print(path, "->", "AUTO-APPROVE" if not issues else "NEEDS REVIEW")
    print(inv.model_dump_json(indent=2))
    for i in issues:
        print("  -", i)
        
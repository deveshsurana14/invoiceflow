from typing import List, Optional
from pydantic import BaseModel

class LineItem(BaseModel):
    description: Optional[str]
    hsn_code: Optional[str]
    quantity: Optional[float]
    taxable_value: Optional[float]

class Invoice(BaseModel):
    vendor_name: Optional[str]
    vendor_gstin: Optional[str]
    buyer_gstin: Optional[str]
    invoice_number: Optional[str]
    invoice_date: Optional[str]   # YYYY-MM-DD
    taxable_value: Optional[float]
    cgst: Optional[float]
    sgst: Optional[float]
    igst: Optional[float]
    total_amount: Optional[float]
    line_items: List[LineItem]
    
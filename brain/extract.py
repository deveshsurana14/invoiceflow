import os, time, mimetypes
from google import genai
from google.genai import types, errors
from schema import Invoice

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

PROMPT = """You are reading an Indian GST purchase invoice. Extract the fields exactly as printed.
Dates as YYYY-MM-DD. Amounts as plain numbers (no commas, no rupee sign).
If a field is not printed, use null. Never guess a GSTIN."""

RETRY_CODES = (429, 500, 503, 504)   # busy / rate limit / temporary server problems


def extract_invoice(path: str) -> Invoice:
    mime = mimetypes.guess_type(path)[0] or "application/pdf"
    data = open(path, "rb").read()
    for attempt in range(5):
        try:
            resp = client.models.generate_content(
                model=MODEL,
                contents=[types.Part.from_bytes(data=data, mime_type=mime), PROMPT],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=Invoice,
                    temperature=0,
                ),
            )
            return Invoice.model_validate_json(resp.text)
        except errors.APIError as e:
            if e.code not in RETRY_CODES or attempt == 4:
                raise
            wait = 5 * 2 ** attempt          # 5, 10, 20, 40 seconds
            print(f"Google returned {e.code}, retrying in {wait}s...", flush=True)
            time.sleep(wait)
            
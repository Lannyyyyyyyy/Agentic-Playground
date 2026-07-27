#!/usr/bin/env python3
"""
Generate a SYNTHETIC TaxML XML fixture in the real production format, so the
adapter (taxml_adapter.py) is testable end-to-end without any real return.

Mirrors the real structure: outer <TaxReturnWithEntityInfo> envelope whose
<documentBody> holds an HTML-ESCAPED inner <TaxReturns>/<USIndividualTaxReturn>/
<<REDACTED_CHANNEL_ID>> with <FORM><FIELD tpsType><value>NUM.</value></FIELD></FORM> fields.
All numbers are fabricated. Writes two years (same auth_id) so they pair.
"""
import html
from pathlib import Path

HERE = Path(__file__).resolve().parent

def field(tag, val, typ="dollar"):
    return f'<{tag} tpsType="{typ}"><value computed="true">{val}.</value></{tag}>'

def inner_xml(year, fields):
    # fields entries may be (tag, val) [dollar default] or (tag, val, type).
    body = "".join(field(f[0], f[1], f[2] if len(f) > 2 else "dollar") for f in fields)
    return (
        '<?xml version="1.0"?>'
        '<TaxReturns xmlns="<REDACTED_INTERNAL_URL>">'
        f'<USIndividualTaxReturn taxYear="{year}" uuid="synthetic-{year}">'
        f'<<REDACTED_CHANNEL_ID>><F1040>{body}</F1040></<REDACTED_CHANNEL_ID>>'
        '</USIndividualTaxReturn></TaxReturns>'
    )

def envelope(year, auth_id, fields):
    inner = inner_xml(year, fields)
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<ns2:TaxReturnWithEntityInfo xmlns:ns2="<REDACTED_INTERNAL_URL>">'
        '<documentInformation>'
        '<format>taxml</format><name>SYNTHETIC</name>'
        f'<taxYear>{year}</taxYear><saveType>endSession</saveType>'
        f'<updatedByAuthId>{auth_id}</updatedByAuthId>'
        '</documentInformation>'
        f'<documentBody>{html.escape(inner)}</documentBody>'
        '<EntityInformation></EntityInformation>'
        '</ns2:TaxReturnWithEntityInfo>'
    )

# Synthetic customer: modest wage earner, refund both years, small YoY change.
# TaxML sign convention (verified against real returns): HREFDUE > 0 = refund,
# HREFDUE < 0 = owe. Here payments > tax, so HREFDUE = TOTPAY - TOTTAX (positive).
AUTH = "9999999999000000001"
TY24 = [("FS", "1", "box1"), ("ST", "CA", "text"), ("W2WAGES", "82000"),
        ("AGINOCHAR", "82000"), ("STDDED", "14600"), ("L39", "67400"),
        ("TOTTAX", "10100"), ("TOTPAY", "12600"), ("HREFDUE", "2500"),
        ("HBALDUE", "0"), ("HSCHCTP", "0")]
TY25 = [("FS", "1", "box1"), ("ST", "CA", "text"), ("W2WAGES", "88000"),
        ("AGINOCHAR", "88000"), ("STDDED", "15000"), ("L39", "73000"),
        ("TOTTAX", "10800"), ("TOTPAY", "14000"), ("HREFDUE", "3200"),
        ("HBALDUE", "0"), ("HSCHCTP", "0")]

def main():
    (HERE / "taxml_sample_2024.xml").write_text(envelope(2024, AUTH, TY24))
    (HERE / "taxml_sample_2025.xml").write_text(envelope(2025, AUTH, TY25))
    print("wrote taxml_sample_2024.xml + taxml_sample_2025.xml (synthetic TaxML envelopes)")

if __name__ == "__main__":
    main()

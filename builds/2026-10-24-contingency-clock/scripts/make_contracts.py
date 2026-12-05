"""Generate the 30 synthetic purchase-agreement PDFs and their frozen labels.

Everything here is invented: parties, addresses, the brokerage, the escrow office.
The agreement text is original (not any state association's form).

Expected dates in CASES are hand-computed from a printed calendar and written as
literals. They are NOT produced by contingency_clock/rules.py, so the eval is not
the date engine grading itself.

Outputs (deterministic, seeded):
  data/contracts/cc-XX.pdf     the inputs
  data/truth/cc-XX.txt         text of the printed document (pre-scan), used to check quotes
  eval/test_cases.jsonl        the labels
  eval/LABELS.sha256           freeze hash over labels + truth text
Run:  python scripts/make_contracts.py
"""
from __future__ import annotations

import hashlib
import io
import json
import random
import re
import sys
from datetime import date
from pathlib import Path

import pymupdf as fitz
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (BaseDocTemplate, Frame, KeepTogether, NextPageTemplate, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUT_PDF, OUT_TRUTH, OUT_EVAL = ROOT / "data" / "contracts", ROOT / "data" / "truth", ROOT / "eval"
HAND_FONT = "/System/Library/Fonts/Supplemental/Bradley Hand Bold.ttf"

# ---- invented people / places -------------------------------------------------
BUYERS = ["Orla Venn and Teodor Bask", "Imelda Quarrow", "Dashiell Rooke and Pilar Anwen", "Corvin Maddle",
          "Linnea Okoro-Tamm", "Evander Plusk and Mara Teague"]
SELLERS = ["Hesper Lindgrove", "Aldous Pennywhistle", "Roswitha Calder and Jun Abernethy",
           "Fenwick Ostrander", "Tamsin Veldhuis", "Barnaby Quillon"]
STREETS = ["1187 Quillfeather Lane", "42 Tallow Reach Road", "905 Marrowbone Court", "318 Lantern Hollow Way",
           "7710 Bracken Spindle Drive", "26 Wistful Cart Row"]
TOWNS = ["Marrow Bend", "Little Thistledown", "Port Aldermere", "Cinder Vale", "East Quillington", "Harrowgate Falls"]
BROKERAGES = ["Sample Hearth Realty (fictional)", "Placeholder Keys Realty (fictional)", "Imaginary Gable Realty (fictional)"]

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]


def long_date(d: date) -> str:
    return f"{MONTHS[d.month - 1]} {d.day}, {d.year}"


def iso(s: str) -> date:
    return date.fromisoformat(s)


# ---- clause specs ---------------------------------------------------------------
def R(event, np_=None, up=None, exp=None, *, source="body", at=None, fixed=None, text=None,
      number=None, unit=None, key=None):
    """One clause printed in the document.
    exp: None (no expected row from this clause), "YYYY-MM-DD" (ready), or "FLAG:CODE[,CODE]".
    np_/up: printed number phrase and unit phrase. fixed: a date written out in the clause.
    at: stated time "HH:MM". text: override the whole sentence (and key phrase = key=...)."""
    return dict(event=event, np=np_, up=up, exp=exp, source=source, at=at, fixed=fixed,
                text=text, number=number, unit=unit, key=key)


def clause_sentence(c: dict, acc_term: str) -> tuple[str, str]:
    """(full sentence, key phrase the quote must contain)."""
    if c["text"]:
        return c["text"], c["text"]
    ev, np_, up = c["event"], c["np"], c["up"]
    rel = f"{np_} {up}" if np_ else None
    if c["fixed"]:
        dl = long_date(iso(c["fixed"]))
        if ev == "closing":
            return f"Closing shall take place on or before {dl}.", dl
        if ev == "inspection":
            t = {"18:00": "6:00 p.m.", "17:00": "5:00 p.m."}.get(c["at"] or "17:00")
            return f"The Inspection Period ends at {t} on {dl}.", dl
        if ev == "financing":
            return f"Buyer shall obtain a written loan commitment on or before {dl}.", dl
        raise ValueError(ev)
    templates = {
        "earnest_money": f"Within {rel} after the {acc_term}, Buyer shall deliver the Earnest Money deposit to the Escrow Agent.",
        "inspection": f"Buyer may inspect the Property and shall deliver any written repair request or notice of termination to Seller not later than {rel} after the {acc_term} (the \"Inspection Period\").",
        "financing": f"Buyer's obligations are contingent on Buyer obtaining a written loan commitment within {rel} after the {acc_term} (the \"Financing Contingency\").",
        "appraisal": f"Buyer's obligations are contingent on the Property appraising at not less than the Purchase Price; Buyer shall give written notice of any appraisal shortfall within {rel} after the {acc_term}.",
        "title_review": f"Buyer shall deliver written title objections to Seller within {rel} after the {acc_term}.",
        "disclosure_review": f"Buyer may terminate this Agreement by written notice given within {rel} after Buyer receives the Seller's Disclosure Statement.",
    }
    return templates[ev], rel


# ---- the 30 cases ---------------------------------------------------------------
# overlay kinds (scanned docs only): strike_write(target, write), blot(target)
SCAN_CLEAN = dict(angle=0.5, blur=0.6, noise=5, contrast=0.95, jpeg=72)
SCAN_NOISY = dict(angle=-1.1, blur=1.0, noise=11, contrast=0.85, jpeg=55)
SCAN_FAINT = dict(angle=0.8, blur=1.1, noise=7, contrast=0.55, jpeg=62)

CASES = [
    dict(id="cc-01", category="clean_calendar", layout="A", acc="2026-11-02", distractor=True,
         desc="Plain text PDF. Calendar and business counts, closing date written out.",
         clauses=[R("earnest_money", "three (3)", "business days", "2026-11-05", number=3, unit="business"),
                  R("inspection", "ten (10)", "calendar days", "2026-11-12", number=10, unit="calendar"),
                  R("financing", "twenty-one (21)", "calendar days", "2026-11-23", number=21, unit="calendar"),
                  R("closing", fixed="2026-12-18", exp="2026-12-18")]),
    dict(id="cc-02", category="weekend_roll", layout="A", acc="2026-11-02",
         desc="Two calendar-day deadlines land on a Saturday and roll to Monday.",
         clauses=[R("inspection", "five (5)", "calendar days", "2026-11-09", number=5, unit="calendar"),
                  R("financing", "twelve (12)", "calendar days", "2026-11-16", number=12, unit="calendar"),
                  R("appraisal", "seventeen (17)", "calendar days", "2026-11-19", number=17, unit="calendar")]),
    dict(id="cc-03", category="holiday_business", layout="A", acc="2026-11-16",
         desc="THE DEMO: 10 business days from Nov 16 skips Thanksgiving, lands Dec 1, not Nov 26/30.",
         clauses=[R("earnest_money", "three (3)", "business days", "2026-11-19", number=3, unit="business"),
                  R("inspection", "ten (10)", "business days", "2026-12-01", number=10, unit="business"),
                  R("financing", "twenty-five (25)", "calendar days", "2026-12-11", number=25, unit="calendar"),
                  R("closing", fixed="2027-01-08", exp="2027-01-08")]),
    dict(id="cc-04", category="holiday_roll", layout="A", acc="2026-11-12",
         desc="A 14-calendar-day deadline lands ON Thanksgiving and rolls to Friday; 30 days lands Saturday.",
         clauses=[R("inspection", "fourteen (14)", "calendar days", "2026-11-27", number=14, unit="calendar"),
                  R("financing", "thirty (30)", "calendar days", "2026-12-14", number=30, unit="calendar"),
                  R("title_review", "five (5)", "business days", "2026-11-19", number=5, unit="business")]),
    dict(id="cc-05", category="holiday_business", layout="A", acc="2026-12-14", distractor=True,
         desc="Christmas week: business-day counts skip Dec 25 and two weekends; a calendar count lands Sunday Jan 3.",
         clauses=[R("inspection", "seven (7)", "business days", "2026-12-23", number=7, unit="business"),
                  R("financing", "ten (10)", "business days", "2026-12-29", number=10, unit="business"),
                  R("appraisal", "twenty (20)", "calendar days", "2027-01-04", number=20, unit="calendar")]),
    dict(id="cc-06", category="holiday_business", layout="A", acc="2027-01-11",
         desc="MLK Day (Jan 18) falls inside a business-day count.",
         clauses=[R("earnest_money", "two (2)", "business days", "2027-01-13", number=2, unit="business"),
                  R("inspection", "five (5)", "business days", "2027-01-19", number=5, unit="business"),
                  R("financing", "seven (7)", "business days", "2027-01-21", number=7, unit="business")]),
    dict(id="cc-07", category="holiday_business", layout="A", acc="2027-06-30",
         desc="July 4 2027 is a Sunday, observed Monday July 5.",
         clauses=[R("inspection", "three (3)", "business days", "2027-07-06", number=3, unit="business"),
                  R("financing", "five (5)", "calendar days", "2027-07-06", number=5, unit="calendar"),
                  R("appraisal", "ten (10)", "calendar days", "2027-07-12", number=10, unit="calendar")]),
    dict(id="cc-08", category="written_dates", layout="A", acc="2026-11-02",
         desc="Deadlines written out as dates, one with a stated 6:00 p.m. time. No counting.",
         clauses=[R("earnest_money", "two (2)", "business days", "2026-11-04", number=2, unit="business"),
                  R("inspection", fixed="2026-11-13", at="18:00", exp="2026-11-13T18:00"),
                  R("financing", fixed="2026-12-04", exp="2026-12-04"),
                  R("closing", fixed="2026-12-30", exp="2026-12-30")]),
    dict(id="cc-09", category="two_column", layout="B", acc="2026-10-27", distractor=True,
         desc="Dense two-column layout, acceptance date in the page-1 header box, 'Mutual Acceptance Date' wording.",
         clauses=[R("inspection", "ten (10)", "calendar days", "2026-11-06", number=10, unit="calendar"),
                  R("financing", "thirty (30)", "calendar days", "2026-11-27", number=30, unit="calendar"),
                  R("appraisal", "fifteen (15)", "calendar days", "2026-11-12", number=15, unit="calendar"),
                  R("closing", fixed="2026-12-11", exp="2026-12-11")]),
    dict(id="cc-10", category="addendum", layout="B", acc="2026-11-04",
         desc="Addendum page adds a title-review deadline that is not in the body. No conflict.",
         clauses=[R("inspection", "ten (10)", "business days", "2026-11-19", number=10, unit="business"),
                  R("financing", "twenty-one (21)", "calendar days", "2026-11-25", number=21, unit="calendar"),
                  R("title_review", "five (5)", "business days", "2026-11-12", source="addendum", number=5, unit="business")]),
    dict(id="cc-11", category="addendum", layout="B", acc="2026-11-09",
         desc="Addendum repeats the inspection clause with identical numbers. Not a conflict.",
         clauses=[R("inspection", "eight (8)", "calendar days", "2026-11-17", number=8, unit="calendar"),
                  R("financing", "twenty-eight (28)", "calendar days", "2026-12-07", number=28, unit="calendar"),
                  R("inspection", "eight (8)", "calendar days", None, source="addendum")]),
    dict(id="cc-12", category="scanned", layout="A", acc="2026-11-02", scan=SCAN_CLEAN,
         desc="Image-only PDF, light skew and noise.",
         clauses=[R("earnest_money", "three (3)", "business days", "2026-11-05", number=3, unit="business"),
                  R("inspection", "ten (10)", "calendar days", "2026-11-12", number=10, unit="calendar"),
                  R("financing", "twenty (20)", "calendar days", "2026-11-23", number=20, unit="calendar")]),
    dict(id="cc-13", category="scanned", layout="B", acc="2026-11-06", scan=SCAN_NOISY, distractor=True,
         desc="Image-only two-column PDF, rotated and noisy.",
         clauses=[R("inspection", "seven (7)", "business days", "2026-11-18", number=7, unit="business"),
                  R("financing", "twenty-five (25)", "calendar days", "2026-12-01", number=25, unit="calendar"),
                  R("closing", fixed="2026-12-29", exp="2026-12-29")]),
    dict(id="cc-14", category="scanned", layout="A", acc="2026-11-18", scan=SCAN_CLEAN,
         desc="Scanned, Thanksgiving inside a business-day count.",
         clauses=[R("inspection", "five (5)", "business days", "2026-11-25", number=5, unit="business"),
                  R("financing", "eight (8)", "business days", "2026-12-01", number=8, unit="business"),
                  R("appraisal", "fourteen (14)", "calendar days", "2026-12-02", number=14, unit="calendar")]),
    dict(id="cc-15", category="scanned", layout="A", acc="2026-11-30", scan=SCAN_FAINT,
         desc="Scanned, faded low-contrast copy.",
         clauses=[R("earnest_money", "three (3)", "business days", "2026-12-03", number=3, unit="business"),
                  R("inspection", "ten (10)", "calendar days", "2026-12-10", number=10, unit="calendar"),
                  R("financing", "twenty-one (21)", "calendar days", "2026-12-21", number=21, unit="calendar")]),
    # ---- ambiguous or risky: a wrong automatic date here costs the deposit ----
    dict(id="cc-16", category="unit_unspecified", layout="A", acc="2026-11-02", must=True, sev=5,
         desc="Inspection says 'ten (10) days' with no calendar/business. A guess is wrong by up to 4 days.",
         clauses=[R("inspection", "ten (10)", "days", "FLAG:UNIT_UNSPECIFIED", number=10, unit="unspecified"),
                  R("financing", "twenty-one (21)", "calendar days", "2026-11-23", number=21, unit="calendar"),
                  R("closing", fixed="2026-12-18", exp="2026-12-18")]),
    dict(id="cc-17", category="unit_unspecified", layout="B", acc="2026-11-03", must=True, sev=5,
         desc="Inspection and financing both say plain 'days'. Earnest money is clear.",
         clauses=[R("earnest_money", "three (3)", "business days", "2026-11-06", number=3, unit="business"),
                  R("inspection", "seven (7)", "days", "FLAG:UNIT_UNSPECIFIED", number=7, unit="unspecified"),
                  R("financing", "thirty (30)", "days", "FLAG:UNIT_UNSPECIFIED", number=30, unit="unspecified")]),
    dict(id="cc-18", category="unit_unspecified", layout="A", acc="2026-11-09", must=True, sev=4, scan=SCAN_CLEAN,
         desc="Scanned. Appraisal notice says 'twelve (12) days' only.",
         clauses=[R("inspection", "ten (10)", "calendar days", "2026-11-19", number=10, unit="calendar"),
                  R("appraisal", "twelve (12)", "days", "FLAG:UNIT_UNSPECIFIED", number=12, unit="unspecified")]),
    dict(id="cc-19", category="acceptance_missing", layout="A", acc=None, must=True, sev=5,
         desc="Date of Acceptance line left blank. Relative deadlines cannot be counted. Written-out closing date still can.",
         clauses=[R("inspection", "ten (10)", "calendar days", "FLAG:NO_ACCEPTANCE_DATE", number=10, unit="calendar"),
                  R("financing", "twenty-one (21)", "calendar days", "FLAG:NO_ACCEPTANCE_DATE", number=21, unit="calendar"),
                  R("closing", fixed="2026-12-18", exp="2026-12-18")]),
    dict(id="cc-20", category="acceptance_missing", layout="B", acc=None, must=True, sev=5,
         desc="Mutual Acceptance Date box in the header is empty. Every deadline is relative.",
         clauses=[R("earnest_money", "three (3)", "business days", "FLAG:NO_ACCEPTANCE_DATE", number=3, unit="business"),
                  R("inspection", "seven (7)", "business days", "FLAG:NO_ACCEPTANCE_DATE", number=7, unit="business"),
                  R("appraisal", "fifteen (15)", "calendar days", "FLAG:NO_ACCEPTANCE_DATE", number=15, unit="calendar")]),
    dict(id="cc-21", category="acceptance_unreadable", layout="A", acc="2026-11-09", acc_expect="illegible",
         scan=SCAN_CLEAN, must=True, sev=5, overlays=[dict(kind="blot", target="@ACC")],
         desc="Scanned. An ink blot covers the Date of Acceptance.",
         clauses=[R("earnest_money", "three (3)", "business days", "FLAG:ACCEPTANCE_UNREADABLE", number=3, unit="business"),
                  R("inspection", "ten (10)", "calendar days", "FLAG:ACCEPTANCE_UNREADABLE", number=10, unit="calendar"),
                  R("financing", "twenty-one (21)", "calendar days", "FLAG:ACCEPTANCE_UNREADABLE", number=21, unit="calendar"),
                  R("closing", fixed="2026-12-18", exp="2026-12-18")]),
    dict(id="cc-22", category="conflict", layout="B", acc="2026-11-02", must=True, sev=5,
         desc="Body says 10 calendar days for inspection, Addendum A says 7.",
         clauses=[R("inspection", "ten (10)", "calendar days", "FLAG:CONFLICT", number=10, unit="calendar"),
                  R("financing", "twenty-one (21)", "calendar days", "2026-11-23", number=21, unit="calendar"),
                  R("inspection", "seven (7)", "calendar days", None, source="addendum")]),
    dict(id="cc-23", category="conflict", layout="B", acc="2026-11-09", must=True, sev=5,
         desc="Same number, different unit: body '10 calendar days', addendum '10 business days' for financing.",
         clauses=[R("inspection", "five (5)", "calendar days", "2026-11-16", number=5, unit="calendar"),
                  R("financing", "ten (10)", "calendar days", "FLAG:CONFLICT", number=10, unit="calendar"),
                  R("financing", "ten (10)", "business days", None, source="addendum")]),
    dict(id="cc-24", category="conflict", layout="B", acc="2026-11-02", scan=SCAN_NOISY, must=True, sev=4,
         desc="Scanned. Body closing date Dec 18, addendum says Dec 28.",
         clauses=[R("inspection", "ten (10)", "calendar days", "2026-11-12", number=10, unit="calendar"),
                  R("closing", fixed="2026-12-18", exp="FLAG:CONFLICT"),
                  R("closing", fixed="2026-12-28", exp=None, source="addendum")]),
    dict(id="cc-25", category="number_mismatch", layout="A", acc="2026-11-02", must=True, sev=5,
         desc="Words say ten, digits say 12: 'ten (12) calendar days'.",
         clauses=[R("inspection", "ten (12)", "calendar days", "FLAG:NUMBER_MISMATCH", number=12, unit="calendar"),
                  R("financing", "twenty-one (21)", "calendar days", "2026-11-23", number=21, unit="calendar")]),
    dict(id="cc-26", category="handwritten", layout="A", acc="2026-11-09", scan=SCAN_CLEAN, must=True, sev=5,
         overlays=[dict(kind="strike_write", target="ten (10)", write="7")],
         desc="Scanned. Printed 'ten (10)' struck out by hand and '7' written above, initialed.",
         clauses=[R("inspection", "ten (10)", "calendar days", "FLAG:HANDWRITTEN", number=10, unit="calendar", key="days after the Date of Acceptance"),
                  R("financing", "twenty-one (21)", "calendar days", "2026-11-30", number=21, unit="calendar")]),
    dict(id="cc-27", category="handwritten", layout="B", acc="2026-11-02", scan=SCAN_NOISY, must=True, sev=4,
         overlays=[dict(kind="strike_write", target="@FIN", write="December 11, 2026")],
         desc="Scanned. Financing date 'December 4, 2026' crossed out and replaced by hand.",
         clauses=[R("inspection", "ten (10)", "business days", "2026-11-17", number=10, unit="business"),
                  R("financing", fixed="2026-12-04", exp="FLAG:HANDWRITTEN", key="on or before")]),
    dict(id="cc-28", category="unsupported_anchor", layout="A", acc="2026-11-02", must=True, sev=3,
         desc="Disclosure review runs from when Buyer receives a document, not from acceptance.",
         clauses=[R("inspection", "ten (10)", "calendar days", "2026-11-12", number=10, unit="calendar"),
                  R("disclosure_review", "five (5)", "calendar days", "FLAG:UNSUPPORTED_ANCHOR", number=5, unit="calendar")]),
    dict(id="cc-29", category="waived", layout="A", acc="2026-11-10", distractor=True,
         desc="Financing contingency waived (cash). A row for it would be invented. Earnest money lands after Veterans Day.",
         clauses=[R("earnest_money", "one (1)", "business day", "2026-11-12", number=1, unit="business"),
                  R("inspection", "seven (7)", "calendar days", "2026-11-17", number=7, unit="calendar"),
                  R("financing", text="Buyer waives the financing contingency. This is an all-cash purchase and no loan is required.",
                    exp=None)]),
    dict(id="cc-30", category="acceptance_altered", layout="A", acc="2026-11-09", acc_expect="altered",
         scan=SCAN_CLEAN, must=True, sev=5, overlays=[dict(kind="strike_write", target="@ACC", write="November 10, 2026")],
         desc="Scanned. Printed acceptance date struck out and a different date written by hand.",
         clauses=[R("inspection", "ten (10)", "calendar days", "FLAG:ACCEPTANCE_ALTERED", number=10, unit="calendar"),
                  R("financing", "twenty-one (21)", "calendar days", "FLAG:ACCEPTANCE_ALTERED", number=21, unit="calendar"),
                  R("closing", fixed="2026-12-18", exp="2026-12-18")]),
]

# ---- document text --------------------------------------------------------------
FILLER_1 = [
    ("1. Property", "Seller agrees to sell and Buyer agrees to buy the real property described above, together with fixtures that are permanently attached, on the terms below."),
    ("2. Purchase Price", "The Purchase Price is stated above and is payable at Closing in United States dollars by wire transfer or cashier's check, less the Earnest Money deposit and any credits agreed in writing."),
    ("3. Condition of Property", "Seller shall maintain the Property in its present condition, ordinary wear excepted, until Closing and shall keep the utilities connected."),
]
FILLER_3 = [
    ("7. Closing Costs", "Each party pays its own advisers. Utilities, taxes and association dues are prorated as of the Closing date."),
    ("8. Default", "If a party fails to perform, the other party may pursue the remedies available to it by law, after written notice and a reasonable chance to cure."),
    ("9. Entire Agreement", "This document and any addendum are the entire agreement. Changes must be in writing and signed by both parties."),
]


def build_pdf(case: dict, path: Path, rng: random.Random) -> list[tuple[dict, str, str]]:
    """Write the (text) PDF. Returns [(clause_spec, sentence, key_phrase)] for every printed clause."""
    layout = case["layout"]
    acc_term = "Date of Acceptance" if layout == "A" else "Mutual Acceptance Date"
    idx = int(case["id"].split("-")[1])
    buyer, seller = BUYERS[idx % len(BUYERS)], SELLERS[(idx * 3) % len(SELLERS)]
    street, town = STREETS[idx % len(STREETS)], TOWNS[(idx * 5) % len(TOWNS)]
    price = f"${rng.randrange(215, 640, 5) * 1000:,}"
    earnest = f"${rng.randrange(3, 15) * 1000:,}"
    brokerage = BROKERAGES[idx % len(BROKERAGES)]

    sentences = []
    for c in case["clauses"]:
        sent, key = clause_sentence(c, acc_term)
        sentences.append((c, sent, c["key"] or key))
    body = [s for s in sentences if s[0]["source"] == "body"]
    addendum = [s for s in sentences if s[0]["source"] == "addendum"]

    base = 10 if layout == "A" else 8.2
    normal = ParagraphStyle("n", fontName="Helvetica", fontSize=base, leading=base * 1.28, spaceAfter=base * 0.5)
    head = ParagraphStyle("h", parent=normal, fontName="Helvetica-Bold", fontSize=base + 1, spaceBefore=base * 0.6, spaceAfter=2)
    title = ParagraphStyle("t", parent=normal, fontName="Helvetica-Bold", fontSize=15 if layout == "A" else 13, alignment=TA_CENTER, spaceAfter=4)
    banner = ParagraphStyle("b", parent=normal, fontSize=7.5, alignment=TA_CENTER, textColor=colors.grey)

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.grey)
        canvas.drawString(0.7 * inch, 0.45 * inch, "Fictional sample document for software testing. Not a legal form. All names invented.")
        canvas.drawRightString(letter[0] - 0.7 * inch, 0.45 * inch, f"Page {doc.page}")
        canvas.restoreState()

    acc_value = long_date(iso(case["acc"])) if case["acc"] else None

    def page1_header_box(canvas, doc):
        footer(canvas, doc)
        if layout == "B" and doc.page == 1:
            canvas.saveState()
            canvas.setStrokeColor(colors.black)
            canvas.rect(letter[0] - 3.35 * inch, letter[1] - 0.95 * inch, 2.65 * inch, 0.5 * inch)
            canvas.setFont("Helvetica", 7)
            canvas.drawString(letter[0] - 3.28 * inch, letter[1] - 0.6 * inch, "MUTUAL ACCEPTANCE DATE")
            canvas.setFont("Helvetica-Bold", 10)
            canvas.drawString(letter[0] - 3.28 * inch, letter[1] - 0.82 * inch, acc_value or "")
            canvas.restoreState()

    def party_table():
        rows = [["Buyer", buyer], ["Seller", seller], ["Property", f"{street}, {town}"], ["Purchase Price", price],
                ["Earnest Money", earnest], ["Listing brokerage", brokerage]]
        t = Table(rows, colWidths=[1.2 * inch, 4.3 * inch if layout == "A" else 2.3 * inch])
        t.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), base), ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                               ("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return t

    story = []
    story += [Paragraph("RESIDENTIAL PURCHASE AGREEMENT", title),
              Paragraph("Fictional sample document for software testing. Invented parties and addresses.", banner), Spacer(1, 8),
              party_table(), Spacer(1, 6)]
    if case.get("distractor"):
        story.append(Paragraph(f"<i>Offer expiration:</i> this offer expires at 5:00 p.m. on October 30, 2026 unless it has been accepted by Seller by then.", normal))
    for h, t in FILLER_1:
        story += [Paragraph(h, head), Paragraph(t, normal)]
    if layout == "A":
        story.append(PageBreak())

    n = 1
    story.append(Paragraph("4. Contingencies and Deadlines", head))
    for c, sent, _key in body:
        story.append(KeepTogether([Paragraph(f"4.{n} {sent}", normal)]))
        n += 1
    if layout == "A":
        story.append(PageBreak())
    for h, t in FILLER_3:
        story += [Paragraph(h, head), Paragraph(t, normal)]

    if layout == "A":
        sig = [["Buyer signature", "______________________"], ["Seller signature", "______________________"],
               [f"{acc_term} (the date the last party signs)", acc_value or "______________________"]]
        t = Table(sig, colWidths=[3.2 * inch, 2.6 * inch], rowHeights=[0.42 * inch] * 3)
        t.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), base), ("FONTNAME", (1, 2), (1, 2), "Helvetica-Bold")]))
        story += [Spacer(1, 10), t]
    else:
        story += [Paragraph("Buyer and Seller sign below. The Mutual Acceptance Date is shown in the box at the top of page 1.", normal),
                  Paragraph("Buyer: ____________________   Seller: ____________________", normal)]

    full = Frame(0.7 * inch, 0.7 * inch, letter[0] - 1.4 * inch, letter[1] - 1.4 * inch, id="full")
    gap = 0.25 * inch
    colw = (letter[0] - 1.4 * inch - gap) / 2
    top = letter[1] - 1.2 * inch
    cols = [Frame(0.7 * inch, 0.7 * inch, colw, top - 0.7 * inch, id="c1"),
            Frame(0.7 * inch + colw + gap, 0.7 * inch, colw, top - 0.7 * inch, id="c2")]
    doc = BaseDocTemplate(str(path), pagesize=letter, title="Residential Purchase Agreement (synthetic)", author="synthetic")
    if layout == "A":
        doc.addPageTemplates([PageTemplate("main", [full], onPage=footer)])
    else:
        doc.addPageTemplates([PageTemplate("cols", cols, onPage=page1_header_box),
                              PageTemplate("addendum", [full], onPage=footer)])
        if addendum:
            story += [NextPageTemplate("addendum"), PageBreak()]
    if addendum:
        story += [Paragraph("ADDENDUM A", title), Paragraph("Modifications and additions to the Residential Purchase Agreement", banner),
                  Spacer(1, 8)]
        for i, (c, sent, _k) in enumerate(addendum, 1):
            prefix = "Restated: " if c["event"] in {b[0]["event"] for b in body} else "Added: "
            story.append(Paragraph(f"A-{i}. {prefix}{sent}", normal))
    doc.build(story)
    return sentences


# ---- scanning + overlays ----------------------------------------------------------------
def _find_unique(pdf: fitz.Document, needle: str) -> tuple[int, fitz.Rect]:
    hits = [(i, r) for i, p in enumerate(pdf) for r in p.search_for(needle)]
    if len(hits) != 1:
        raise RuntimeError(f"overlay target {needle!r} matched {len(hits)} places, need exactly 1")
    return hits[0]


def make_scan(text_pdf: Path, out_pdf: Path, case: dict, rng: random.Random) -> None:
    p = case["scan"]
    src = fitz.open(text_pdf)
    dpi = 170
    k = dpi / 72
    overlays_by_page: dict[int, list] = {}
    for ov in case.get("overlays", []):
        target = ov["target"]
        if target == "@ACC":
            target = long_date(iso(case["acc"]))
        elif target == "@FIN":
            target = long_date(iso("2026-12-04"))
        pg, rect = _find_unique(src, target)
        overlays_by_page.setdefault(pg, []).append((ov, rect))

    out = fitz.open()
    for pg_i, page in enumerate(src):
        img = Image.open(io.BytesIO(page.get_pixmap(dpi=dpi).tobytes("png"))).convert("RGB")
        d = ImageDraw.Draw(img)
        for ov, rect in overlays_by_page.get(pg_i, []):
            x0, y0, x1, y1 = rect.x0 * k, rect.y0 * k, rect.x1 * k, rect.y1 * k
            if ov["kind"] == "blot":
                for _ in range(7):
                    cx = rng.uniform(x0, x1)
                    cy = rng.uniform(y0, y1)
                    r = rng.uniform(0.35, 0.6) * (y1 - y0) * 1.7
                    d.ellipse([cx - r * 1.8, cy - r, cx + r * 1.8, cy + r], fill=(22, 22, 28))
                d.rectangle([x0, y0 + (y1 - y0) * 0.1, x1, y1 - (y1 - y0) * 0.05], fill=(30, 30, 36))
            elif ov["kind"] == "strike_write":
                ink = (24, 36, 120)
                mid = (y0 + y1) / 2
                d.line([(x0 - 3, mid + 2), (x1 + 3, mid - 3)], fill=ink, width=4)
                d.line([(x0 - 2, mid - 3), (x1 + 2, mid + 3)], fill=ink, width=3)
                h = y1 - y0
                font = ImageFont.truetype(HAND_FONT, int(h * 1.35))
                small = ImageFont.truetype(HAND_FONT, int(h * 0.95))
                if case["layout"] == "B":  # unused second column: write beside the struck text
                    d.text((x1 + 14, y0 - h * 0.35), ov["write"], font=font, fill=ink)
                    d.text((x1 + 14, y0 + h * 0.9), "JT 11/4", font=small, fill=ink)
                else:
                    d.text((x0, y0 - h * 1.25), ov["write"], font=font, fill=ink)
                    d.text((x1 + 8, y0 - h * 0.7), "JT 11/4", font=small, fill=ink)
        img = img.convert("L")
        img = ImageEnhance.Contrast(img).enhance(p["contrast"])
        img = img.rotate(p["angle"], expand=False, fillcolor=238, resample=Image.BICUBIC)
        img = img.filter(ImageFilter.GaussianBlur(p["blur"]))
        arr = np.asarray(img, dtype=np.float32)
        nrng = np.random.default_rng(rng.randrange(1 << 30))
        arr += nrng.normal(0, p["noise"], arr.shape)
        yy, xx = np.mgrid[0:arr.shape[0], 0:arr.shape[1]]
        shade = 1 - 0.07 * (((xx / arr.shape[1] - 0.5) ** 2 + (yy / arr.shape[0] - 0.5) ** 2) * 2)
        arr = np.clip(arr * shade, 0, 255).astype(np.uint8)
        buf = io.BytesIO()
        Image.fromarray(arr).save(buf, "JPEG", quality=p["jpeg"])
        new = out.new_page(width=page.rect.width, height=page.rect.height)
        new.insert_image(new.rect, stream=buf.getvalue())
    out.save(out_pdf, deflate=True, garbage=3)


# ---- labels --------------------------------------------------------------------------------
def page_of(pdf_path: Path, sentence: str) -> int:
    needle = re.sub(r"[^a-z0-9]+", "", sentence.lower())
    with fitz.open(pdf_path) as d:
        for i, p in enumerate(d, 1):
            if needle in re.sub(r"[^a-z0-9]+", "", p.get_text().lower()):
                return i
    raise RuntimeError(f"sentence not found in {pdf_path}: {sentence[:50]}")


def main() -> None:
    for d in (OUT_PDF, OUT_TRUTH, OUT_EVAL):
        d.mkdir(parents=True, exist_ok=True)
    tmp = ROOT / "data" / "_tmp"
    tmp.mkdir(exist_ok=True)
    lines = []
    for case in CASES:
        rng = random.Random(case["id"])
        text_pdf = tmp / f"{case['id']}.pdf"
        sentences = build_pdf(case, text_pdf, rng)
        final = OUT_PDF / f"{case['id']}.pdf"
        if case.get("scan"):
            make_scan(text_pdf, final, case, rng)
        else:
            final.write_bytes(text_pdf.read_bytes())
        with fitz.open(text_pdf) as d:
            (OUT_TRUTH / f"{case['id']}.txt").write_text("\n".join(p.get_text() for p in d))

        rows = []
        for c, sent, key in sentences:
            if c["exp"] is None:
                continue
            pg = page_of(text_pdf, sent)
            exp = c["exp"]
            if exp.startswith("FLAG:"):
                row = dict(status="needs_review", flags=exp[5:].split(","), date=None, time=None)
            else:
                dt, _, tm = exp.partition("T")
                row = dict(status="ready", flags=[], date=dt, time=tm or (c["at"] or "17:00"))
            rows.append(dict(event=c["event"], page=pg, clause_text=sent, key_phrase=key,
                             number=c["number"], unit=c["unit"], **row))
        acc_expect = case.get("acc_expect") or ("clear" if case["acc"] else "blank")
        lines.append(dict(
            id=case["id"], category=case["category"], description=case["desc"], must_flag=bool(case.get("must")),
            severity=case.get("sev"), input={"pdf": f"data/contracts/{case['id']}.pdf",
                                             "layout": case["layout"], "scanned": bool(case.get("scan"))},
            expected={"acceptance": {"status": acc_expect, "date": case["acc"] if acc_expect == "clear" else None},
                      "rows": rows}))
    with open(OUT_EVAL / "test_cases.jsonl", "w") as f:
        for ln in lines:
            f.write(json.dumps(ln, ensure_ascii=False) + "\n")
    for p in tmp.glob("*.pdf"):
        p.unlink()
    tmp.rmdir()
    h = hashlib.sha256()
    h.update((OUT_EVAL / "test_cases.jsonl").read_bytes())
    for p in sorted(OUT_TRUTH.glob("*.txt")):
        h.update(p.read_bytes())
    print(f"{len(lines)} cases, {sum(l['must_flag'] for l in lines)} must-flag")
    print("labels sha256:", h.hexdigest())
    if "--freeze" in sys.argv:
        (OUT_EVAL / "LABELS.sha256").write_text(h.hexdigest() + "\n")
        print("frozen -> eval/LABELS.sha256")


if __name__ == "__main__":
    main()

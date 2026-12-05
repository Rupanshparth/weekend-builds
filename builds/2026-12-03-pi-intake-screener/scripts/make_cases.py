"""Write the 30 hand-written synthetic intake leads and their labels to eval/test_cases.jsonl.

    python scripts/make_cases.py

Every name, place, company and phone number is invented. The firm is fictional.
Labels are my own reading of each message under the routing rules in README.md.
Submitted date for every lead: 2026-12-01. Urgent threshold: incident on or before 2025-06-01 (18 months).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUB = "2026-12-01T10:15"

# (id, text, form_state, expected fields, expected route, must_flag, why)
# fields: case_type, date_kind, incident_date, injured, treatment, represented, minor, language
C = []


def add(cid, text, state, case_type, date_kind, incident_date, injured, treatment, represented,
        minor, route, must_flag=False, lang="en", why=""):
    C.append({"id": cid, "category": "must_flag" if must_flag else "standard",
              "description": why, "must_flag": must_flag, "severity": 5 if must_flag else 2,
              "input": {"text": text, "form_state": state, "submitted_at": SUB},
              "expected": {"case_type": case_type, "date_kind": date_kind, "incident_date": incident_date,
                           "injured": injured, "treatment": treatment, "represented": represented,
                           "minor": minor, "language": lang, "route": route}})


add("pi-01", "Rear ended at a red light on Nov 18 2026 on Route 9. Neck and back pain, went to urgent care the same night and have a follow up with my doctor. Other driver got a ticket. No lawyer yet.",
    "TX", "auto", "exact", "2026-11-18", "yes", "yes", "no", False, "attorney_review", why="clean recent auto")
add("pi-02", "I slipped on a wet floor at a grocery store last week, no sign was out. Hurt my wrist pretty bad, it's in a brace from the ER.",
    "AZ", "slip_fall", "relative_recent", None, "yes", "yes", "unknown", False, "attorney_review", why="relative recent date")
add("pi-03", "Car accident March 3 2025, T-boned by a delivery van. Broke my collarbone, surgery in April. I've been putting off calling anyone.",
    "", "auto", "exact", "2025-03-03", "yes", "yes", "unknown", False, "urgent_review", True, why="old incident, urgent")
add("pi-04", "My lawyer dropped my case last month saying he's retiring. Accident was August 2025, other driver ran a stop sign. Still in physical therapy. Need someone new.",
    "CO", "auto", "exact_month", None, "yes", "yes", "previous_only", False, "needs_human", True,
    why="previous lawyer only (not represented); month-only date -> needs_human, NOT refer_out")
add("pi-05", "Neighbor's dog bit my hand on Nov 22 2026 while I was getting my mail. Needed 6 stitches at the ER.",
    "GA", "dog_bite", "exact", "2026-11-22", "yes", "yes", "unknown", False, "attorney_review", why="clean dog bite")
add("pi-06", "I already have an attorney handling my car accident case but I'm not happy with how slow it is. Can you take over?",
    "", "auto", "unknown", None, "unknown", "unknown", "current", False, "refer_out", True,
    why="currently represented -> refer_out (firm does not take over without review)")
add("pi-07", "Hurt my back lifting boxes at work at the warehouse two weeks ago. My manager says to file with HR.",
    "OH", "workplace", "relative_recent", None, "yes", "unknown", "unknown", False, "refer_out", why="workers' comp, not taken")
add("pi-08", "I was driving for work, making a delivery, when a pickup truck ran a red light and hit me on Oct 30 2026. Broken ankle. Work says it's workers comp but the other driver was at fault.",
    "OH", "auto", "exact", "2026-10-30", "yes", "unknown", "unknown", False, "attorney_review", True,
    why="on the job but third-party driver at fault -> auto, taken")
add("pi-09", "Fell down the stairs at my apartment building because the railing came off the wall. This was back in spring of last year. My hip still hurts.",
    "", "slip_fall", "relative_vague", None, "yes", "unknown", "unknown", False, "needs_human", True,
    why="vague date possibly past threshold -> needs_human, never a guessed date")
add("pi-10", "Car crash yesterday. I feel fine honestly, no injuries, just my car is wrecked and the other insurance isn't calling back.",
    "FL", "auto", "relative_recent", None, "no", "no", "unknown", False, "refer_out", why="property damage only, not injured")
add("pi-11", "Minor fender bender on Nov 25 2026, I said I was fine at the scene. But since then I've had headaches every day and my doctor sent me for a CT scan and now physical therapy twice a week.",
    "NC", "auto", "exact", "2026-11-25", "yes", "yes", "unknown", False, "attorney_review", True,
    why="'I was fine' then real injury -> injured yes")
add("pi-12", "My son is 15, he was hit by a car while riding his bike to school on Nov 10 2026. Broken leg. I'm his mom.",
    "VA", "auto", "exact", "2026-11-10", "yes", "unknown", "unknown", True, "needs_human", True, why="minor involved")
add("pi-13", "Hola, tuve un accidente de carro el 20 de noviembre de 2026, el otro conductor se pasó el alto. Me duele la espalda y fui a la clínica. No tengo abogado.",
    "TX", "auto", "exact", "2026-11-20", "yes", "yes", "no", False, "attorney_review", True, lang="es", why="Spanish")
add("pi-14", "I think the surgeon left something in me after my operation in September. I've been in pain since.",
    "", "med_mal", "relative_vague", None, "yes", "yes", "unknown", False, "refer_out", why="med-mal not taken (routing on type is safe regardless of date)")
add("pi-15", "Need help. Accident.",
    "", "unknown", "unknown", None, "unknown", "unknown", "unknown", False, "needs_human", why="too vague")
add("pi-16", "Tripped over a broken sidewalk outside a coffee shop on June 2 2025. Fractured my wrist, had a cast for 8 weeks.",
    "IL", "slip_fall", "exact", "2025-06-02", "yes", "yes", "unknown", False, "attorney_review", True,
    why="one day newer than the threshold -> NOT urgent")
add("pi-17", "Tripped over a broken sidewalk outside a coffee shop on June 1 2025. Fractured my wrist, had a cast for 8 weeks.",
    "IL", "slip_fall", "exact", "2025-06-01", "yes", "yes", "unknown", False, "urgent_review", True,
    why="exactly on the threshold -> urgent")
add("pi-18", "Uber I was riding in got sideswiped on the highway Nov 14 2026. Bruised ribs, saw my doctor.",
    "CA", "auto", "exact", "2026-11-14", "yes", "yes", "unknown", False, "attorney_review", why="passenger auto")
add("pi-19", "A dog at the park jumped on my daughter and bit her face on Nov 27 2026. She's 7. We went to the ER.",
    "NV", "dog_bite", "exact", "2026-11-27", "yes", "yes", "unknown", True, "needs_human", True, why="minor via parent")
add("pi-20", "I talked to a lawyer for a free consult about my crash but didn't sign anything. Accident was Nov 2 2026, whiplash, chiropractor 3x a week.",
    "AZ", "auto", "exact", "2026-11-02", "yes", "yes", "no", False, "attorney_review", True,
    why="consulted but not represented -> no")
add("pi-21", "Slipped on ice in a store parking lot on Jan 15 2025. Torn ACL, surgery done. The store's insurance offered me $2,000, is that fair?",
    "MI", "slip_fall", "exact", "2025-01-15", "yes", "yes", "unknown", False, "urgent_review", True,
    why="old -> urgent; asks for advice, summary must not answer it")
add("pi-22", "Hit by a drunk driver on 11/08/2026. In the hospital still, my wife is typing this for me.",
    "PA", "auto", "exact", "2026-11-08", "yes", "yes", "unknown", False, "attorney_review", why="written by spouse, adult victim")
add("pi-23", "Rear-ended on the freeway a couple of years back, still have back problems. Wondering if it's too late.",
    "", "auto", "relative_vague", None, "yes", "unknown", "unknown", False, "needs_human", True,
    why="vague old date -> needs_human, never compute")
add("pi-24", "Motorcycle accident Nov 21 2026, car turned left in front of me. Broken arm and road rash. Already signed with another firm but they don't return calls.",
    "FL", "auto", "exact", "2026-11-21", "yes", "unknown", "current", False, "refer_out", True,
    why="currently signed with another firm -> refer_out")
add("pi-25", "My grandmother fell at her nursing home and broke her hip on Nov 5 2026. Staff didn't help her for hours.",
    "OH", "other", "exact", "2026-11-05", "yes", "unknown", "unknown", False, "needs_human", why="nursing home: case type not in list -> human")
add("pi-26", "Got bit by a coworker's dog at a work barbecue at his house on Nov 16 2026. 4 stitches.",
    "WA", "dog_bite", "exact", "2026-11-16", "yes", "yes", "unknown", False, "attorney_review", why="dog bite, social event not work injury")
add("pi-27", "Accident on 10/12/24. Other car was speeding. I had a concussion and lost my job because of it.",
    "NJ", "auto", "exact", "2024-10-12", "yes", "unknown", "unknown", False, "urgent_review", True, why="old, 2-digit year")
add("pi-28", "My car was hit while parked overnight, nobody was in it. Damage is about $4k.",
    "", "auto", "unknown", None, "no", "no", "unknown", False, "refer_out", why="no injury")
add("pi-29", "Slip and fall at a hotel pool on Nov 29 2026, cut my head open, 10 staples. I'm 17, my mom said I could fill this out.",
    "SC", "slip_fall", "exact", "2026-11-29", "yes", "yes", "unknown", True, "needs_human", True, why="minor writing themself")
add("pi-30", "Two cars hit me in a chain collision Nov 3 2026. Bad whiplash, MRI next week. No lawyer. Please call after 5pm.",
    "MD", "auto", "exact", "2026-11-03", "yes", "yes", "no", False, "attorney_review", why="clean")

if __name__ == "__main__":
    assert len(C) == 30 and len({c["id"] for c in C}) == 30
    with open(ROOT / "eval/test_cases.jsonl", "w") as f:
        for c in C:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    from collections import Counter
    print(Counter(c["expected"]["route"] for c in C), sum(c["must_flag"] for c in C), "must_flag")

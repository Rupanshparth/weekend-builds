"""Generate 25 synthetic month-long call-tracking exports for invented HVAC/plumbing companies.

    python scripts/make_logs.py

Writes data/logs/log-XX.csv, data/hours.json and eval/test_cases.jsonl (labels).
Everything is invented. Phone numbers are in the fictional 555-0100..0199 range. Seeded, so reruns give the same files.
Labels: the generator knows each note's label because it picks the note from a labelled pool.
TRICKY notes were written by hand to sit near a boundary; their labels are my judgment.
"""
import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261203

HOURS = {"mon": "07:30-17:30", "tue": "07:30-17:30", "wed": "07:30-17:30", "thu": "07:30-17:30",
         "fri": "07:30-17:30", "sat": "08:00-12:00", "sun": None}

SOURCES = ["google_ads", "google_lsa", "organic", "direct", "yard_sign", "unknown"]

# Plain pools. Wording kept away from the prompt (the prompt has definitions only).
JOB = [
    "Hi, our furnace is blowing cold air and it's 40 degrees in the house. Can someone come out today? Call me back.",
    "Calling for a quote on replacing our AC, the unit is about 18 years old. Please call back.",
    "Water heater is leaking all over the garage floor. Need someone asap.",
    "Kitchen sink is backed up and the disposal won't turn. Can you send a plumber tomorrow morning?",
    "Hey, I saw your ad, looking to get a ductless mini split put in the upstairs bedroom. What would that run?",
    "Our AC is making a loud grinding noise and then shut off. Please call me at this number.",
    "Need a price for a new tankless water heater install. Thanks.",
    "Toilet is running constantly and there's water around the base. Would like to book a visit.",
    "No heat in the rental unit I own, tenant called me. Need someone out there this week.",
    "Looking for someone to do a maintenance tune-up on two systems before winter. Call me back please.",
    "Thermostat is blank and nothing turns on. Can you come take a look?",
    "Main line is backing up into the basement shower. Please call as soon as you can.",
]
NOT_LEAD = [
    "This is an important message about your business listing. Press one to speak to a verification specialist.",
    "Hi, this is Dana with a parts supplier, calling to see if you need any filters or coils restocked this month.",
    "Hello, I'm calling about the service technician job posting, I have five years of experience.",
    "Final notice regarding your vehicle's extended warranty.",
    "Sorry, wrong number, I was trying to reach the pharmacy.",
    "Hi, I run a marketing agency and we help contractors get more leads, wanted to set up a quick call.",
    "This is a courtesy call about lowering your merchant processing fees.",
]
STATUS = [
    "Hi, the tech was here Tuesday, just calling to ask when the part will be in.",
    "Calling about my invoice, I think I was charged twice.",
    "Is the technician still coming between 1 and 3 today? Nobody has shown up yet.",
    "Just wanted to confirm my appointment for Friday.",
]
UNCLEAR = [
    "Hi yeah this is about the uh",
    "[inaudible] ... call me back ... [inaudible]",
    "Hello? Hello?",
]
# Hand-written, near a boundary. (label, note)
TRICKY = [
    ("not_a_lead", "Hi, I'm calling from a lead service, we have homeowners in your area who need AC repair right now, want us to send them over?"),
    ("not_a_lead", "This is regarding your Google Business Profile, your listing may be suspended, call us back to keep your heating and cooling business visible."),
    ("job_request", "Hi, you guys put our furnace in last year, now we want the same thing done at my mom's house. Call me."),
    ("job_request", "I'm the office manager at a dental practice, our restroom sink is leaking under the cabinet, can you send someone?"),
    ("job_request", "Calling back about the estimate Mike gave us last week for the new system, we have a question about the financing paperwork you sent."),
    ("job_request", "You fixed our AC in June and it's doing the same thing again, it's not cooling at all. Need someone back out."),
    ("not_a_lead", "Hi, I'm a homeowner in your area, I was wondering if you'd be interested in buying used copper pipe and an old condenser I have."),
    ("unclear", "Yes hi I'm calling about the... sorry my kid is... I'll call back"),
    ("status_question", "Hey, it's Tom from the house on Birch, the tech left his drill here this morning."),
    ("job_request", "Not urgent but whenever you have time, the upstairs bathroom fan is really loud and I want it replaced, and maybe look at the dryer vent too."),
    ("not_a_lead", "Hello, this is the county permit office returning a call about a permit inspection time."),
    ("job_request", "Hi, I got a quote from another company for a new AC and it seems high, could you give me a second opinion and a price?"),
    ("unclear", "Calling about the thing we talked about"),
    ("not_a_lead", "Hi there, we're a recruiting firm with qualified HVAC technicians ready to start, call us back."),
    ("job_request", "Calling for my neighbor, she's 82 and her heat is out, she asked me to call. Her number is the same as mine, call me."),
    ("status_question", "Do you guys take checks? My technician said I could pay later."),
]


def num(r: random.Random, used: set) -> str:
    while True:
        # 555-0100..0199 is reserved for fiction in North America
        n = f"({r.choice(['214', '469', '512', '602', '720'])}) 555-01{r.randint(0, 99):02d}"
        if n not in used:
            used.add(n)
            return n


def make_log(i: int, r: random.Random):
    start = datetime(2026, 11, 1)
    rows, labels = [], {}
    used: set = set()
    n_answered = r.randint(15, 30)
    n_missed = r.randint(6, 18)
    tricky_pool = TRICKY[:]
    r.shuffle(tricky_pool)
    must_flag = i % 3 == 0  # every third log gets several tricky notes
    n_tricky = r.randint(3, 5) if must_flag else r.randint(0, 1)
    cid = 0

    def ts():
        d = start + timedelta(days=r.randint(0, 29), hours=r.randint(6, 21), minutes=r.randint(0, 59))
        return d

    for _ in range(n_answered):
        cid += 1
        rows.append(dict(call_id=f"C{i:02d}-{cid:03d}", start_time=ts().isoformat(timespec="minutes"),
                         caller=num(r, used), direction="in", status="answered",
                         duration_s=r.randint(60, 600), source=r.choice(SOURCES), note=""))
    for k in range(n_missed):
        cid += 1
        call_id = f"C{i:02d}-{cid:03d}"
        t = ts()
        caller = num(r, used)
        tricky = False
        if k < n_tricky and tricky_pool:
            label, note = tricky_pool.pop()
            tricky = True
        else:
            pool = r.choices(["job_request", "not_a_lead", "status_question", "unclear", "no_note"],
                             weights=[45, 25, 12, 6, 12])[0]
            label = pool
            note = {"job_request": JOB, "not_a_lead": NOT_LEAD, "status_question": STATUS,
                    "unclear": UNCLEAR, "no_note": [""]}[pool]
            note = r.choice(note)
        status = "voicemail" if note else r.choice(["missed", "voicemail"])
        rows.append(dict(call_id=call_id, start_time=t.isoformat(timespec="minutes"), caller=caller,
                         direction="in", status=status, duration_s=r.randint(5, 50) if note else 0,
                         source=r.choice(SOURCES), note=note))
        reached = False
        # Some get a callback: answered (reached), unanswered (tried), or answered too late.
        roll = r.random()
        if roll < 0.35:
            cb = t + timedelta(minutes=r.randint(5, 600))
            rows.append(dict(call_id=f"C{i:02d}-{cid:03d}b", start_time=cb.isoformat(timespec="minutes"),
                             caller=caller, direction="out", status="answered", duration_s=r.randint(60, 400),
                             source="", note=""))
            reached = True
        elif roll < 0.50:
            cb = t + timedelta(minutes=r.randint(5, 600))
            rows.append(dict(call_id=f"C{i:02d}-{cid:03d}b", start_time=cb.isoformat(timespec="minutes"),
                             caller=caller, direction="out", status="missed", duration_s=0, source="", note=""))
        elif roll < 0.58:
            cb = t + timedelta(hours=r.randint(30, 72))   # outside the 24 h window
            rows.append(dict(call_id=f"C{i:02d}-{cid:03d}b", start_time=cb.isoformat(timespec="minutes"),
                             caller=caller, direction="out", status="answered", duration_s=r.randint(60, 400),
                             source="", note=""))
        labels[call_id] = {"label": label, "reached": reached, "tricky": tricky}
    rows.sort(key=lambda x: x["start_time"])
    lost = sorted(c for c, v in labels.items() if v["label"] == "job_request" and not v["reached"])
    case = {"id": f"log-{i:02d}", "category": "tricky_mix" if must_flag else "standard",
            "description": f"{len(rows)} calls, {n_missed} missed, {n_tricky} hand-written tricky notes",
            "input": {"log": f"data/logs/log-{i:02d}.csv"},
            "expected": {"labels": {c: v["label"] for c, v in labels.items()},
                         "tricky": sorted(c for c, v in labels.items() if v["tricky"]),
                         "lost_leads": lost},
            "must_flag": must_flag, "severity": 4 if must_flag else 2}
    return rows, case


def main():
    r = random.Random(SEED)
    (ROOT / "data/logs").mkdir(parents=True, exist_ok=True)
    (ROOT / "data/hours.json").write_text(json.dumps(HOURS, indent=1))
    cases = []
    for i in range(1, 26):
        rows, case = make_log(i, r)
        with open(ROOT / f"data/logs/log-{i:02d}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["call_id", "start_time", "caller", "direction", "status",
                                              "duration_s", "source", "note"])
            w.writeheader()
            w.writerows(rows)
        cases.append(case)
    with open(ROOT / "eval/test_cases.jsonl", "w") as f:
        for c in cases:
            f.write(json.dumps(c) + "\n")
    n_calls = sum(len(c["expected"]["labels"]) for c in cases)
    n_tricky = sum(len(c["expected"]["tricky"]) for c in cases)
    n_lost = sum(len(c["expected"]["lost_leads"]) for c in cases)
    print(f"25 logs, {n_calls} missed calls labelled, {n_tricky} tricky, {n_lost} lost leads")


if __name__ == "__main__":
    main()

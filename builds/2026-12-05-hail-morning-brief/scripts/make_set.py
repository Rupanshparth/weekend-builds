"""Sample 40 real NOAA SPC hail report comments (public domain), stratified by what the comment says.
Data: https://www.spc.noaa.gov/climo/reports/YYMMDD_rpts_hail.csv for every 2nd day 2025-04-01..2025-05-31
(./run.sh data downloads them)."""
import csv, glob, io, json, random, re

rows = []
for f in sorted(glob.glob("data/spc/*_rpts_hail.csv")):
    day = f.split("/")[-1][:6]
    txt = open(f, encoding="latin-1").read().replace("\x00", "")
    for i, r in enumerate(csv.DictReader(io.StringIO(txt))):
        if r.get("Comments"):
            r["day"], r["row"] = day, i
            rows.append(r)
STRATA = [("damage", r"damag|roof|window|siding|windshield|vehicle", 10),
          ("mixed", r"mostly|few|up to|ranged|pea|nickel to|to golf|to quarter", 10),
          ("correction", r"[Cc]orrect", 6), ("mping", r"mPING", 7), ("other", r".", 7)]
random.seed(11)
used, out = set(), []
for name, rx, n in STRATA:
    pool = [r for r in rows if re.search(rx, r["Comments"]) and (r["day"], r["row"]) not in used
            and (name == "mping" or "mPING" not in r["Comments"])]
    for r in random.sample(pool, n):
        used.add((r["day"], r["row"]))
        out.append({"id": f"spc-{r['day']}-{r['row']}", "stratum": name, "day": r["day"], "time": r["Time"],
                    "size_hundredths": int(r["Size"]), "county": r["County"], "state": r["State"], "comment": r["Comments"]})
with open("data/hail_40.jsonl", "w") as f:
    for o in out:
        f.write(json.dumps(o) + "\n")
print(len(out))

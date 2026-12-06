"""Load one SPC day file into report dicts."""
import csv
import io

from .config import ROOT


def load_day(day: str) -> list[dict]:
    txt = (ROOT / f"data/spc/{day}_rpts_hail.csv").read_text(encoding="latin-1").replace("\x00", "")
    return [{"row": i, "time": r["Time"], "size_hundredths": int(r["Size"]), "location": r["Location"],
             "county": r["County"], "state": r["State"], "comment": r["Comments"]}
            for i, r in enumerate(csv.DictReader(io.StringIO(txt)))]

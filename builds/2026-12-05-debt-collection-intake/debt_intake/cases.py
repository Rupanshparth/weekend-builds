"""Load eval cases, joining real complaint text from data/cfpb_36.jsonl (rebuilt by scripts/make_set.py)."""
import json

from .config import ROOT


def load():
    texts = {}
    src = ROOT / "data/cfpb_36.jsonl"
    if src.exists():
        texts = {d["complaint_id"]: d for d in map(json.loads, open(src))}
    out = []
    for c in map(json.loads, open(ROOT / "eval/test_cases.jsonl")):
        if "complaint_id" in c["input"]:
            d = texts.get(c["input"]["complaint_id"])
            if d is None:
                continue
            c["input"]["text"] = d["text"]
            c["cfpb"] = {k: d[k] for k in ("cfpb_sub_issue", "cfpb_flag", "company", "product")}
        out.append(c)
    return out

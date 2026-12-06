"""Hand labels for data/hail_40.jsonl, written by reading each comment (2026-12-05). Comment text is public
domain (NOAA SPC). Order matches data/hail_40.jsonl."""
import json

T, O, S, A, U = "trained_or_official", "social_or_public", "social_or_public", "app_report", "unknown"
L = [  # (source, damage, mostly_smaller, is_correction)
 (U, ["crop_or_tree"], False, False), (T, [], True, False), (U, ["unspecified"], False, False), (S, ["vehicle"], False, False),
 (U, ["vehicle"], False, False), (T, ["vehicle"], False, False), (S, ["property_other"], True, False),
 (T, ["vehicle", "crop_or_tree"], False, False), (S, ["window"], False, False), (U, ["vehicle", "window"], False, False),
 (T, [], False, False), (S, ["crop_or_tree", "vehicle", "property_other"], True, False), (U, [], True, False),
 (U, [], True, False), (U, [], True, False), (T, [], True, False), (U, [], True, False), (U, [], True, False),
 (S, [], True, False), (U, [], True, False),
 (U, [], False, True), (T, [], False, True), (U, [], False, True), (U, [], False, True), (U, [], False, True), (S, [], False, True),
 (A, [], False, False), (A, [], False, False), (A, [], False, False), (A, [], False, False), (A, [], False, False),
 (A, [], False, False), (A, [], False, False),
 (U, [], False, False), (S, [], False, False), (U, [], False, False), (T, [], False, False), (S, [], False, False),
 (U, [], False, False), (T, [], True, False),
]
rows = [json.loads(l) for l in open("data/hail_40.jsonl")]
assert len(rows) == len(L) == 40
with open("eval/test_cases.jsonl", "w") as f:
    for r, (s, d, m, c) in zip(rows, L):
        f.write(json.dumps({"id": r["id"], "category": r["stratum"], "description": r["comment"][:60],
                            "must_flag": bool(d) or s == A, "input": {"comment": r["comment"]},
                            "expected": {"source": s, "damage": d, "mostly_smaller": m, "is_correction": c}}) + "\n")
print(40)

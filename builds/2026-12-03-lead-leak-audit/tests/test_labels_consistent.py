"""With the frozen labels fed in, the code must reproduce every expected lost-lead list."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lead_leak.pipeline import audit_log, load_hours  # noqa: E402


def test_code_matches_labels_on_all_25_logs():
    for line in open(ROOT / "eval/test_cases.jsonl"):
        c = json.loads(line)
        labels = {k: {"label": v} for k, v in c["expected"]["labels"].items() if v != "no_note"}
        text = (ROOT / c["input"]["log"]).read_text()
        audit, meta = audit_log(text, load_hours(), saved_labels=labels)
        assert sorted(m.call.call_id for m in audit.lost_leads) == c["expected"]["lost_leads"], c["id"]
        assert not meta["missing_ids"], c["id"]

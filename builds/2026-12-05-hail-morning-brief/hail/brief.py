"""Plain code: turn one day of SPC hail reports (+ the model's reads) into a ranked county list for roofers.
SPC daily files list only hail of 1.00 in or larger (NWS severe threshold), 12Z to 12Z, preliminary."""
from collections import defaultdict


def tier(size):
    return "2 in+" if size >= 200 else "1.5-2 in" if size >= 150 else "1-1.5 in"


def _minutes(t):
    t = str(t).zfill(4)
    m = int(t[:2]) * 60 + int(t[2:])
    return m if m >= 720 else m + 1440          # SPC day runs 12Z to 12Z


def brief(reports: list[dict]) -> list[dict]:
    """reports: SPC rows (time, size_hundredths, county, state) + model fields. Returns counties, best first."""
    by = defaultdict(list)
    for r in reports:
        by[(r["county"], r["state"])].append(r)
    out = []
    for (county, state), rs in by.items():
        events = [r for r in rs if not r.get("is_correction")] or rs[:1]   # a correction is not a new report
        sources = {r.get("source", "unknown") for r in rs}
        known = sources - {"unknown"}
        times = [_minutes(r["time"]) for r in events if str(r.get("time", "")).isdigit()]
        spread = (max(times) - min(times)) if len(times) >= 2 else 0
        confirmed = "trained_or_official" in sources or (len(events) >= 2 and (len(known) >= 2 or spread >= 30))
        damage = sorted({d for r in rs for d in r.get("damage", [])})
        max_size = max(r["size_hundredths"] for r in rs)
        flags = []
        if sources == {"app_report"}:
            flags.append("app reports only")
        if sources == {"unknown"}:
            flags.append("source not stated")
        if not confirmed:
            flags.append("not confirmed")
        if all(r.get("mostly_smaller") for r in rs):
            flags.append("most hail smaller than the max")
        status = "worth a look" if confirmed and "most hail smaller than the max" not in flags else "check first"
        out.append({"county": county, "state": state, "reports": len(events), "max_in": max_size / 100, "tier": tier(max_size),
                    "damage": damage, "confirmed": confirmed, "flags": flags, "status": status})
    out.sort(key=lambda c: (c["status"] != "worth a look", -c["max_in"], -len(c["damage"]), -c["reports"]))
    return out

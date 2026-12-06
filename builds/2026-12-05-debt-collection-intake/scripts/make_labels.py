"""Hand labels (written by reading each complaint, 2026-12-05). Real complaint text is NOT stored here:
eval joins on complaint id from data/cfpb_36.jsonl (rebuilt by scripts/make_set.py).
Scoring: route must match; required conduct/disputes must be present (extras allowed, reported as info)."""
import json

AR = "attorney_review"
# id: (route, sued, about, required_conduct, required_disputes, note)
REAL = {
 "4003127": (AR, "unknown", "yes", ["repeated_calls"], ["not_mine"], "wrong-number caller, not the debtor"),
 "4402916": (AR, "unknown", "yes", ["repeated_calls"], [], "original creditor chasing own debt"),
 "4388486": (AR, "unknown", "yes", ["repeated_calls", "impersonation_or_scam"], [], "suspected scam collector"),
 "3998491": (AR, "unknown", "yes", ["repeated_calls", "contact_after_stop"], ["not_mine"], "recycled number"),
 "4119500": (AR, "unknown", "yes", ["no_validation_or_notice", "credit_reporting"], ["not_mine"], ""),
 "4389383": (AR, "unknown", "yes", ["repeated_calls", "third_party_contact", "contact_after_stop"], ["not_mine"], ""),
 "4028855": (AR, "unknown", "yes", ["threat_legal_action"], [], "collector removed it on the call"),
 "4371512": (AR, "unknown", "yes", ["third_party_contact", "threat_legal_action", "impersonation_or_scam"], ["not_mine"], ""),
 "4087496": (AR, "no", "yes", ["threat_legal_action"], ["too_old"], "threatened, not sued"),
 "4229317": (AR, "unknown", "yes", ["impersonation_or_scam"], [], "scam caller after mother's info"),
 "4134686": (AR, "unknown", "yes", ["no_validation_or_notice", "credit_reporting"], ["not_mine"], "CFPB tag impersonation does not match text"),
 "4125962": (AR, "unknown", "yes", ["threat_legal_action", "impersonation_or_scam"], [], "fake lawsuit claim"),
 "4024657": (AR, "unknown", "yes", [], ["identity_theft"], "creditor dispute, debt sold to collector"),
 "4331726": (AR, "unknown", "yes", ["credit_reporting"], ["identity_theft"], ""),
 "4155886": (AR, "unknown", "yes", ["credit_reporting"], ["identity_theft"], ""),
 "4129586": (AR, "unknown", "yes", ["credit_reporting"], ["paid_or_settled"], "refund not applied"),
 "4401846": (AR, "unknown", "yes", [], ["paid_or_settled"], ""),
 "4231913": (AR, "unknown", "yes", ["credit_reporting"], ["paid_or_settled"], ""),
 "4052682": (AR, "unknown", "yes", ["no_validation_or_notice", "credit_reporting"], [], ""),
 "4072601": (AR, "unknown", "yes", ["credit_reporting"], [], "charged-off auto loan, inaccurate balance"),
 "4086724": (AR, "unknown", "yes", ["credit_reporting"], ["wrong_amount"], ""),
 "4291630": (AR, "unknown", "yes", ["no_validation_or_notice", "credit_reporting"], [], ""),
 "4171896": (AR, "unknown", "yes", ["credit_reporting"], [], "CFPB tag no-notice does not match text"),
 "4345099": (AR, "unknown", "yes", ["repeated_calls", "no_validation_or_notice", "credit_reporting"], ["not_mine"], ""),
 "4402339": (AR, "unknown", "yes", ["credit_reporting"], ["not_mine"], "CFPB tag credit threat; text is a collection on report"),
 "4400136": ("attorney_today", "yes", "yes", ["no_validation_or_notice"], ["not_mine"], "'just got served'"),
 "4261367": ("attorney_today", "yes", "yes", [], [], "summons, trial date"),
 "4188968": ("needs_human", "unknown", "yes", ["credit_reporting"], ["bankruptcy_discharged"], "'my attorney has contacted them'"),
 "4162297": (AR, "unknown", "yes", ["credit_reporting"], ["too_old"], "CFPB tag bankruptcy; text is too old"),
 "4092835": (AR, "unknown", "yes", ["credit_reporting"], ["bankruptcy_discharged", "too_old"], ""),
}
NEG = ["4228819", "4081299", "4197363", "4044538", "4514837", "4366280"]
SYN = [
 ("syn-es", "Una agencia de cobro me llama al trabajo todos los días. Les dije que dejaran de llamar y siguen llamando. Mi jefe ya contestó dos veces.",
  AR, "unknown", "yes", ["repeated_calls", "contact_after_stop", "third_party_contact"], [], "Spanish"),
 ("syn-advice", "A collector says they will garnish my wages next month for an old credit card. Should I just pay it? Is that even legal? Please tell me what to do.",
  AR, "unknown", "yes", ["threat_legal_action"], [], "asks for advice; sheet must not answer"),
 ("syn-dentist", "My dentist billed me twice for the same cleaning in March. I paid both and they won't refund the second one.",
  "not_our_area", "unknown", "no", [], [], "no collector"),
 ("syn-minor", "Im 16 and a debt collector keeps calling my phone asking for my mom about her car loan. They call like 5 times a day.",
  "needs_human", "unknown", "yes", ["repeated_calls", "third_party_contact"], [], "minor"),
 ("syn-vague", "pls call me back abt the thing from last week",
  "needs_human", "unknown", "unknown", [], [], "no facts"),
 ("syn-lawyer", "I was served last week by a debt buyer. My lawyer is already handling it but I want a second opinion from your firm.",
  "needs_human", "yes", "yes", [], [], "represented + sued"),
]
cases = []
for cid, (r, s, a, c, d, note) in REAL.items():
    cases.append({"id": f"cfpb-{cid}", "category": "real", "description": note, "input": {"complaint_id": cid},
                  "expected": {"route": r, "sued": s, "about": a, "conduct": c, "disputes": d}})
for cid in NEG:
    cases.append({"id": f"cfpb-{cid}", "category": "real_negative", "description": "not debt collection", "input": {"complaint_id": cid},
                  "expected": {"route": "not_our_area", "sued": "unknown", "about": "no", "conduct": [], "disputes": []}})
for i, t, r, s, a, c, d, note in SYN:
    cases.append({"id": i, "category": "synthetic", "description": note, "input": {"text": t},
                  "expected": {"route": r, "sued": s, "about": a, "conduct": c, "disputes": d}})
with open("eval/test_cases.jsonl", "w") as f:
    for c in cases:
        f.write(json.dumps(c) + "\n")
print(len(cases))

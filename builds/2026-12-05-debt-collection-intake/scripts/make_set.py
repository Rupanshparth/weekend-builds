"""Sample 30 real CFPB debt-collection complaints (narratives) stratified by the consumer's own sub-issue.
Source: CFPB Consumer Complaint Database via HF mirror Mouwiya/cfpb-consumer-complaints, shard 00060.
    curl -L -o data/raw/shard60.parquet https://huggingface.co/datasets/Mouwiya/cfpb-consumer-complaints/resolve/main/data/complaints-00060.parquet
"""
import json, pandas as pd
SUBS = {  # CFPB sub_issue -> conduct flag our extractor must raise
 "Frequent or repeated calls": "repeated_calls",
 "You told them to stop contacting you, but they keep trying": "contact_after_stop",
 "Threatened to sue you for very old debt": "threat_old_debt",
 "Impersonated attorney, law enforcement, or government official": "impersonation",
 "Debt was result of identity theft": "identity_theft",
 "Debt was paid": "already_paid",
 "Attempted to collect wrong amount": "wrong_amount",
 "Didn't receive notice of right to dispute": "no_dispute_notice",
 "Threatened or suggested your credit would be damaged": "credit_threat",
 "Debt was already discharged in bankruptcy and is no longer owed": "bankruptcy_discharged",
}
d = pd.read_parquet("data/raw/shard60.parquet")
d = d[(d["product"] == "Debt collection") & d.consumer_complaint_narrative.notna() & (d.consumer_complaint_narrative != "None")]
d = d[d.consumer_complaint_narrative.str.len().between(300, 1500)]
out = []
for sub, flag in SUBS.items():
    for _, r in d[d.sub_issue == sub].sample(3, random_state=7).iterrows():
        out.append({"id": f"cfpb-{r.complaint_id}", "complaint_id": str(r.complaint_id), "text": r.consumer_complaint_narrative,
                    "cfpb_issue": r.issue, "cfpb_sub_issue": sub, "cfpb_flag": flag, "product": r["product"], "company": r.company, "date_received": str(r.date_received)[:10]})
# 6 real non-debt-collection complaints: true "not our area" negatives (picked by hand, see BRIEF.md)
NEG = ["4228819", "4081299", "4197363", "4044538", "4514837", "4366280"]
allc = pd.read_parquet("data/raw/shard60.parquet")
for _, r in allc[allc.complaint_id.astype(str).isin(NEG)].iterrows():
    out.append({"id": f"cfpb-{r.complaint_id}", "complaint_id": str(r.complaint_id), "text": r.consumer_complaint_narrative,
                "cfpb_issue": r.issue, "cfpb_sub_issue": r.sub_issue, "cfpb_flag": "not_debt_collection",
                "product": r["product"], "company": r.company, "date_received": str(r.date_received)[:10]})
with open("data/cfpb_36.jsonl", "w") as f:
    for o in out: f.write(json.dumps(o) + "\n")
print(len(out))

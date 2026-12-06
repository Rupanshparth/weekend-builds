# weekend-builds

Small, finished builds that test one AI model on one real business task, each with an honest eval.

| Build | What it does |
|---|---|
| [2026-10-24-contingency-clock](builds/2026-10-24-contingency-clock) | Reads a synthetic purchase agreement, lists contingency deadlines with the quoted clause, holds ambiguous ones for a human, exports an .ics from approved rows only. |
| [2026-12-03-lead-leak-audit](builds/2026-12-03-lead-leak-audit) | Reads a month of (synthetic) home-services call logs and lists job requests that were missed and never reached within 24 h; unclear voicemails go to a person. |
| [2026-12-03-pi-intake-screener](builds/2026-12-03-pi-intake-screener) | Turns a personal-injury web lead into a fact sheet and a suggested route; the model only fills fields and quotes, code routes, no advice. Tested on synthetic leads and 30 public NHTSA complaints. |
| [2026-12-03-nameplate-to-quote](builds/2026-12-03-nameplate-to-quote) | Reads an AC data-plate photo, decodes size and age in code, picks a quote tier or asks for a clearer photo. Tested on rendered plates and 11 real public photos (by reference). |
| [2026-12-05-debt-collection-intake](builds/2026-12-05-debt-collection-intake) | Sorts messages from people chased by debt collectors for a consumer-protection law firm: lawyer today if sued, lawyer review, or a person; no advice. Tested on 36 real CFPB complaints (rebuilt by script, not published) + 6 written cases. |
| [2026-12-05-hail-morning-brief](builds/2026-12-05-hail-morning-brief) | Turns the government's overnight hail reports into a morning brief for roofing companies: which counties to look at first and which lone reports to double-check. Tested on real NOAA SPC reports. |

`shared/eval/` is the generic eval harness the builds use (JSONL cases, runner, pluggable scorers, markdown reports, multi-run consistency). All sample data in these builds is synthetic.

MIT licensed. See each build's folder for its own LICENSE.

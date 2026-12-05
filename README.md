# weekend-builds

Small, finished builds that test one AI model on one real business task, each with an honest eval.

| Build | What it does |
|---|---|
| [2026-10-24-contingency-clock](builds/2026-10-24-contingency-clock) | Reads a synthetic purchase agreement, lists contingency deadlines with the quoted clause, holds ambiguous ones for a human, exports an .ics from approved rows only. |
| [2026-12-03-lead-leak-audit](builds/2026-12-03-lead-leak-audit) | Reads a month of (synthetic) home-services call logs and lists job requests that were missed and never reached within 24 h; unclear voicemails go to a person. |
| [2026-12-03-pi-intake-screener](builds/2026-12-03-pi-intake-screener) | Turns a personal-injury web lead into a fact sheet and a suggested route; the model only fills fields and quotes, code routes, no advice. Tested on synthetic leads and 30 public NHTSA complaints. |
| [2026-12-03-nameplate-to-quote](builds/2026-12-03-nameplate-to-quote) | Reads an AC data-plate photo, decodes size and age in code, picks a quote tier or asks for a clearer photo. Tested on rendered plates and 11 real public photos (by reference). |

`shared/eval/` is the generic eval harness the builds use (JSONL cases, runner, pluggable scorers, markdown reports, multi-run consistency). All sample data in these builds is synthetic.

MIT licensed. See each build's folder for its own LICENSE.

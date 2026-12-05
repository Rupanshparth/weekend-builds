# Nameplate-to-Quote

A homeowner sends a photo of their outdoor AC unit's data plate. The shop gets the system size, its age and a replacement quote tier, or "need a clearer photo" when the size can't be read for sure.

![demo](assets/demo.gif)

The model only transcribes the plate and says how readable each field is. It never fills in a character. Plain code checks the format for that brand, decodes the size and year, and picks the tier.

![architecture](assets/architecture.png)

> Everything is invented: 4 brands, their decoding rules and the price sheet. Plates are rendered by a script, so they are much cleaner than real ones. This shows the design, not accuracy on real photos.

## Requirements

- Python 3.10+
- An OpenAI API key, only for live reads and the eval. The 30 sample photos open with saved reads and no key.

## Setup and run

```bash
git clone <this repo> && cd weekend-builds/builds/2026-12-03-nameplate-to-quote
cp .env.example .env        # add OPENAI_API_KEY
./run.sh                    # creates .venv, installs, starts the app at http://localhost:8501
```

Other commands:

```bash
./run.sh test                               # 8 tests, no key needed
./run.sh eval                               # 30 photos x 3 runs (needs a key, about $0.30)
python eval/run_eval.py --stress            # 16 harder photos x 3 runs (about $0.17)
python cli.py plate-16 --saved              # CLI, no key
python scripts/make_plates.py               # regenerate the photos and labels
```

## Expected output

`python cli.py plate-16 --saved` (a Corvale plate, model CVL14C; the 14 is efficiency, the C is the size):

```
2.5 TON, TIER B
  Tier B (2.5 ton): $7,900-9,800 installed (illustrative price sheet).
  Built 2016, about 10 years old.
```

`python cli.py plate-04 --saved` (glare over the model number): `NEED A CLEARER PHOTO`, no quote.

## Decoding rules (invented brands)

| Brand | Size from | Year from |
|---|---|---|
| Northwind Comfort | `NWC-4A036-1`: 036 = 36,000 BTU = 3 ton | `NW` + YY + week |
| Bellhaven Air | `BH036R`: 036 = 3 ton | `B` + YYYY |
| Corvale | `CVL16C`: the letter (A=1.5 ... G=5 ton); digits are efficiency | `C` + YY + MM |
| Larkfield | `LKF-H36`: 36 = 3 ton | week + YY + `L` (week first) |

A value that doesn't match its brand's format (a misread brand, an O for a 0) gets "need a clearer photo".

## Eval

Labels come from what the renderer drew, frozen by hash before the first call. Reports: [eval/report.md](eval/report.md), [eval/report_stress.md](eval/report_stress.md), [eval/report_real.md](eval/report_real.md).

Real data: 11 public data-plate photos from InspectApedia.com (Carrier, ICP, Lennox, Mitsubishi, Trane, York families), used by reference only. The photos are not in this repo: `eval/real_sources.csv` lists URL, label and fetch date, and `python scripts/fetch_real.py` downloads them to a gitignored folder. The demo footage uses rendered test plates only.

| gpt-6.2-sol, 3 runs | Result |
|---|---|
| Main set (30 plates) fully right | 30 of 30, every run |
| Stress: blur 3.5 | 8 of 12 read, 4 asked for a clearer photo |
| Stress: blur 4.5 | 1 of 12 read, 11 asked |
| Stress: blur 5.5 | 12 of 12 asked |
| Stress: one size digit smudged | 12 of 12 asked |
| Real public photos (11), fully right | 11 of 11, every run |
| Wrong size quoted, all sets | 0 of 171 |

## Cost and speed

About $0.003 per photo (90 main-eval calls cost $0.27), 3.6 seconds (p95 4.5 s). Prices from the provider's page on 2026-12-03.

## Known limits

- Only 11 real photos, all from one site and fairly readable. Real homeowner photos will be worse. One real model number (N4A318AKC100) was once read as N4A31BAKC100 before a label fix rerun; the format check rejected it, so no size was quoted.
- Invented decoding rules. Real brands differ and change formats over the years.
- Corvale's size letter has no check digit: a misread letter would give a wrong size without warning. It didn't happen here.
- Doesn't size the house (no load calculation). It reads what's installed now.

## License

MIT, see [LICENSE](LICENSE).

#!/usr/bin/env bash
# ./run.sh          -> installs deps, starts the app (saved reads, no API key)
# ./run.sh data     -> re-downloads the 31 NOAA SPC hail files (public domain)
# ./run.sh test     -> unit tests, no key needed
# ./run.sh eval     -> 40 real comments x 3 runs, writes eval/report.md (needs a key, about $0.15)
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -d .venv ]; then python3 -m venv .venv; fi
. .venv/bin/activate
pip install -q -r requirements.txt
if [ ! -f .env ]; then cp .env.example .env; fi
case "${1:-app}" in
  data) for i in $(seq 0 2 60); do d=$(python3 -c "import datetime as t;print((t.date(2025,4,1)+t.timedelta($i)).strftime('%y%m%d'))"); curl -sf -o data/spc/${d}_rpts_hail.csv https://www.spc.noaa.gov/climo/reports/${d}_rpts_hail.csv; done ;;
  eval) python eval/run_eval.py ;;
  test) python -m pytest -q tests ;;
  app)  streamlit run app.py ;;
  *)    echo "usage: ./run.sh [app|data|eval|test]"; exit 2 ;;
esac

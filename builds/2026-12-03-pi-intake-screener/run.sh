#!/usr/bin/env bash
# ./run.sh          -> installs deps, starts the app (sample leads work with no API key)
# ./run.sh test     -> unit tests, no key needed
# ./run.sh eval     -> 30 leads x 3 runs, writes eval/report.md (needs a key, about $0.25)
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -d .venv ]; then python3 -m venv .venv; fi
. .venv/bin/activate
pip install -q -r requirements.txt
if [ ! -f .env ]; then cp .env.example .env; echo "Created .env from .env.example (add OPENAI_API_KEY for live screening and the eval)."; fi
case "${1:-app}" in
  eval) python eval/run_eval.py ;;
  test) python -m pytest -q tests ;;
  app)  streamlit run app.py ;;
  *)    echo "usage: ./run.sh [app|eval|test]"; exit 2 ;;
esac

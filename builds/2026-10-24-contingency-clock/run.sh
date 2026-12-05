#!/usr/bin/env bash
# One command: ./run.sh            -> installs deps, starts the app (sample results work with no API key)
#              ./run.sh eval       -> runs the 30-contract eval 3 times, writes eval/report.md (needs a key, about $2)
#              ./run.sh test       -> unit tests, no key needed
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d .venv ]; then python3 -m venv .venv; fi
. .venv/bin/activate
pip install -q -r requirements.txt

if [ ! -f .env ]; then cp .env.example .env; echo "Created .env from .env.example (add OPENAI_API_KEY for live reads and the eval)."; fi

case "${1:-app}" in
  eval) python eval/run_eval.py ;;
  test) python -m pytest -q tests ;;
  app)  streamlit run app.py ;;
  *)    echo "usage: ./run.sh [app|eval|test]"; exit 2 ;;
esac

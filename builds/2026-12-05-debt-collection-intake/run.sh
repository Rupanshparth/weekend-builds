#!/usr/bin/env bash
# ./run.sh          -> installs deps, starts the app (sample messages work with no API key)
# ./run.sh data     -> downloads one public CFPB shard (31 MB) and rebuilds data/cfpb_36.jsonl
# ./run.sh test     -> unit tests, no key needed
# ./run.sh eval     -> 42 cases x 3 runs, writes eval/report.md (needs a key, about $0.50)
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -d .venv ]; then python3 -m venv .venv; fi
. .venv/bin/activate
pip install -q -r requirements.txt
if [ ! -f .env ]; then cp .env.example .env; echo "Created .env from .env.example (add OPENAI_API_KEY for live screening and the eval)."; fi
case "${1:-app}" in
  data) mkdir -p data/raw && curl -L -o data/raw/shard60.parquet https://huggingface.co/datasets/Mouwiya/cfpb-consumer-complaints/resolve/main/data/complaints-00060.parquet && python scripts/make_set.py ;;
  eval) python eval/run_eval.py ;;
  test) python -m pytest -q tests ;;
  app)  streamlit run app.py ;;
  *)    echo "usage: ./run.sh [app|data|eval|test]"; exit 2 ;;
esac

#!/bin/bash
set -e
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
export DYLD_FALLBACK_LIBRARY_PATH="/opt/homebrew/lib:/usr/local/lib:/usr/lib:${DYLD_FALLBACK_LIBRARY_PATH:-}"
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
.venv/bin/python -c "import weasyprint, jinja2" 2>/dev/null || .venv/bin/python -m pip install -r requirements.txt
exec .venv/bin/python main.py

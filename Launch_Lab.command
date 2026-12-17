#!/bin/bash
# Mac: double-click to install the libraries (first time only) and open the lab in your browser.
cd "$(dirname "$0")"
if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py

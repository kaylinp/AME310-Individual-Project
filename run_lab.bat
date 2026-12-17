@echo off
REM Windows: double-click to install the libraries (first time only) and open the lab in your browser.
cd /d "%~dp0"
python -m pip install -r requirements.txt
python -m streamlit run app.py
pause

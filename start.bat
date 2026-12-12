@echo off
cd /d "%~dp0"
start "ELM emulator" cmd /k "venv\Scripts\activate && python -m elm -n 35000 -s car"
ping 127.0.0.1 -n 4 >nul
start "ALTai" cmd /k "venv\Scripts\activate && streamlit run app.py"

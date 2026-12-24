@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
py -3.12 -m venv .venv
if errorlevel 1 goto failed
:install
if exist ".venv\pipe_matcher-ready" goto run
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto failed
echo ready > ".venv\pipe_matcher-ready"
:run
".venv\Scripts\python.exe" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8522 --browser.gatherUsageStats false
if errorlevel 1 goto failed
exit /b 0
:failed
echo Check Python 3.12 x64, Python Launcher and Internet connection.
pause
exit /b 1

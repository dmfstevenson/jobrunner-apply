@echo off
rem Sets itself up the first time, then opens the app.
cd /d "%~dp0"
set PY=py -3
%PY% -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1 || set PY=python
%PY% -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 (
  echo You need Python 3.10 or newer. Get it from https://www.python.org/downloads/ and tick "Add Python to PATH".
  pause
  exit /b 1
)
if not exist .venv\ready (
  echo Setting up. This happens once and takes a few minutes.
  %PY% -m venv .venv && .venv\Scripts\python -m pip install --quiet --disable-pip-version-check -r requirements.txt && echo ok> .venv\ready
)
if not exist .venv\ready (
  echo Setup didn't finish. The message above says why. Check your internet connection, then try again.
  pause
  exit /b 1
)
.venv\Scripts\python -m jobrunner_apply %*
if errorlevel 1 pause

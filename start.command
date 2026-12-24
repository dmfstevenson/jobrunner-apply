#!/bin/sh
# Sets itself up the first time, then opens the app.
cd "$(dirname "$0")" || exit 1
PY=$(command -v python3 || command -v python)
if [ -z "$PY" ] || ! "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
  echo "You need Python 3.10 or newer. Get it from https://www.python.org/downloads/ and try again."
  printf "Press Enter to close. "; read -r _; exit 1
fi
if [ ! -f .venv/ready ]; then
  echo "Setting up. This happens once and takes a few minutes."
  if "$PY" -m venv .venv && .venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt; then touch .venv/ready
  else echo "Setup didn't finish. The message above says why. Check your internet connection, then try again."; printf "Press Enter to close. "; read -r _; exit 1; fi
fi
exec .venv/bin/python -m jobrunner_apply "$@"

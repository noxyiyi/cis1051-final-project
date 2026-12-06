#!/bin/zsh
cd -- "$(dirname -- "$0")" || exit 1
if command -v python3 >/dev/null 2>&1; then
    python3 'CAT♥Fish.py'
    result=$?
else
    print "Python 3 is required. Use a Python 3 installation that includes Tkinter."
    result=1
fi
if (( result != 0 )); then
    read "?Press Return to close this window."
fi
exit "$result"

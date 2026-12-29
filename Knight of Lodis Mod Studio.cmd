@echo off
rem Knight of Lodis Mod Studio launcher (Windows)
setlocal
cd /d "%~dp0"

rem Find a Python 3 that actually runs. A "where" hit can be the Microsoft Store
rem stub (a 0-byte alias in WindowsApps) or a broken "py" launcher, so test each.
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 goto :run_py
python -c "import sys" >nul 2>nul
if not errorlevel 1 goto :run_python

echo Python 3 was not found. Install Python 3 from https://www.python.org/ and run this file again.
pause
goto :eof

:run_py
py -3 studio.py %*
if errorlevel 1 goto :failed
goto :eof

:run_python
python studio.py %*
if errorlevel 1 goto :failed
goto :eof

:failed
echo The studio exited with an error.
pause
goto :eof

@echo off
rem Knight of Lodis Mod Studio launcher (Windows)
setlocal
cd /d "%~dp0"

rem The launcher needs the rest of the studio folder next to it. If the zip was
rem opened in Explorer and the launcher run from inside it (Windows copies only
rem this file to a temp folder), or only this file was extracted, studio.py is
rem missing - explain how to fix that instead of letting Python print Errno 2.
if not exist "%~dp0studio.py" goto :noscript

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
echo If the message above mentions a missing file or "studio.py", extract the
echo WHOLE zip to a normal folder (right-click the zip, Extract All) and run the
echo launcher from that folder - do not run it from inside the zip.
pause
goto :eof

:noscript
echo studio.py was not found next to this launcher (%~dp0).
echo Extract the WHOLE zip to a normal folder first (right-click the zip, Extract All),
echo then double-click "Knight of Lodis Mod Studio.cmd" inside that folder.
echo Do not run the launcher from inside the zip (Windows then copies only this file).
pause
goto :eof

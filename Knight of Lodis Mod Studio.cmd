@echo off
rem Knight of Lodis Mod Studio launcher (Windows)
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 studio.py %*
  goto :eof
)
where python >nul 2>nul
if %errorlevel%==0 (
  python studio.py %*
  goto :eof
)
echo Python 3 was not found. Install Python 3 from https://www.python.org/ and run this file again.
pause

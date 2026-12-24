@echo off
setlocal
cd /d "%~dp0"
echo Save your work and exit Sublime Text first.
choice /C YN /N /M "Restore previous settings? [Y/N] "
if errorlevel 2 exit /b
if exist "%~dp0runtime\Mirage.exe" (
  "%~dp0runtime\Mirage.exe" uninstall
) else (
  where py.exe >nul 2>&1
  if errorlevel 1 (python -I -B "%~dp0mirage.py" uninstall) else (py -3 -I -B "%~dp0mirage.py" uninstall)
)
pause

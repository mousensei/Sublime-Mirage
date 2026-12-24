@echo off
setlocal
cd /d "%~dp0"
echo Sublime Mirage - Windows 11
echo Save your work and exit Sublime Text first.
echo [1] Full - UI, Chinese menus, wrap, encoding, LSP completion
echo [2] Appearance - UI, Chinese menus and bracket colors
echo [3] Uninstall - restore previous settings
echo [4] Cancel
choice /C 1234 /N /M "Select 1-4: "
if errorlevel 4 exit /b
if errorlevel 3 (set "mode=uninstall") else if errorlevel 2 (set "mode=appearance") else (set "mode=full")
if exist "%~dp0runtime\Mirage.exe" (
  "%~dp0runtime\Mirage.exe" %mode%
) else (
  where py.exe >nul 2>&1
  if errorlevel 1 (python -I -B "%~dp0mirage.py" %mode%) else (py -3 -I -B "%~dp0mirage.py" %mode%)
)
if errorlevel 1 echo Check README.md. Source users need Python 3.10+ or the Windows bundle.
pause

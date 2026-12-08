@echo off
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo Node.js not found. Open index.html or install Node.js 18+.
  start "" "%~dp0index.html"
  pause
  exit /b
)
start "" /min cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:5173"
node server.js
pause

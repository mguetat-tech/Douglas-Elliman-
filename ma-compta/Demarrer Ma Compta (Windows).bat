@echo off
REM Double-cliquez sur ce fichier pour lancer Ma compta (Windows).
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo Node.js n est pas installe. Voir le fichier LISEZ-MOI.md, etape 1.
  pause
  exit /b 1
)
node server.js
pause

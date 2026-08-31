@echo off
REM AI Monitor Test Script

echo ============================================================
echo AI Monitor Test
echo ============================================================
echo.

call venv\Scripts\activate.bat

set AI_BEARER_TOKEN=app-Ew6QMH5ur2ysNT16uTy08lrp
set TIMEOUT=8
set SLOW_MS=8000

REM ERP credentials
set ERP_USERNAME=
set ERP_PASSWORD=

REM CRM credentials
set CRM_USERNAME=
set CRM_PASSWORD=

REM Laser Cloud credentials
set LC_USERNAME=
set LC_PASSWORD=

echo Running monitor...
echo.

python monitor.py

pause

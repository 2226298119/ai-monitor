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

echo AI_BEARER_TOKEN: %AI_BEARER_TOKEN%
echo TIMEOUT: %TIMEOUT%
echo SLOW_MS: %SLOW_MS%
echo.

python monitor.py

pause

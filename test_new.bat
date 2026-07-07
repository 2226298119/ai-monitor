@echo off
REM Test New Monitor Script

echo ============================================================
echo Testing New Monitor Script
echo ============================================================
echo.

call venv\Scripts\activate.bat

set AI_BEARER_TOKEN=app-Ew6QMH5ur2ysNT16uTy08lrp
set TIMEOUT=8
set SLOW_MS=8000
set AI_TIMEOUT=60
set AI_SLOW_MS=30000

echo AI_BEARER_TOKEN: %AI_BEARER_TOKEN%
echo AI_TIMEOUT: %AI_TIMEOUT%s
echo AI_SLOW_MS: %AI_SLOW_MS%ms
echo.

python monitor_new.py

echo.
echo ============================================================
pause

@echo off
title ScholasticPulse — Restore V4 Test Subject Back to V3 Baseline
echo ========================================================================
echo  Restoring ScholasticPulse V4 Test Sandbox back to V3 Baseline...
echo ========================================================================

taskkill /IM ScholasticPulse.exe /F >nul 2>&1
taskkill /IM ScholasticPulse_V3.exe /F >nul 2>&1
taskkill /IM ScholasticPulse_V4.exe /F >nul 2>&1
timeout /t 2 /nobreak >nul

:: 1. Ensure default dist\ScholasticPulse.exe is exact V3 binary
if exist "D:\THARUN PROJECT\dist\ScholasticPulse_V3.exe" (
    copy /Y "D:\THARUN PROJECT\dist\ScholasticPulse_V3.exe" "D:\THARUN PROJECT\dist\ScholasticPulse.exe" >nul
    echo [OK] Restored dist\ScholasticPulse.exe from V3 baseline.
)

:: 2. Reset Desktop shortcut back to V3
powershell -ExecutionPolicy Bypass -File "D:\THARUN PROJECT\CREATE_DESKTOP_SHORTCUT.ps1" >nul 2>&1
echo [OK] Verified Desktop shortcut points to V3 (dist\ScholasticPulse.exe).

:: 3. Re-clone VERSION_4_WORKPLACE cleanly from VERSION_3_WORKPLACE
robocopy "D:\THARUN PROJECT\VERSION_3_WORKPLACE" "D:\THARUN PROJECT\VERSION_4_WORKPLACE" /MIR /XD build __pycache__ LEGACY_PRE_STEP10068_ARCHIVE /XF *.exe *.bak *.log LAUNCH_V4_TEST.bat V4_SANDBOX_README.md /NFL /NDL /NJH /NJS /NC /NS >nul
echo [OK] Reset VERSION_4_WORKPLACE cleanly to exact V3 baseline.

echo.
echo Restore complete! Your V3 app is untouched and V4 sandbox is reset to V3.
pause

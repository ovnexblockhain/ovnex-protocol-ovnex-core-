@echo off
setlocal enabledelayedexpansion
title OVNEX Desktop Wallet
chcp 65001 >nul 2>&1
cd /d "%~dp0"

echo.
echo  ========================================
echo   OVNEX Desktop Wallet - Launcher
echo  ========================================
echo.

REM ── OPTION 1: Try Electron (Node.js) ──────────────────────────────────
where node >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo [*] Node.js found, launching Electron app...
    if not exist "node_modules\electron" (
        echo     Installing dependencies (first run, may take a minute)...
        npm install
        if %ERRORLEVEL% NEQ 0 (
            echo     npm install failed. Check your internet connection.
            goto :no_node
        )
    )
    npx electron . 2>nul
    if %ERRORLEVEL% EQU 0 goto :end
    echo     Electron launch failed. Trying fallback...
)

:no_node
REM ── Node.js not found — show honest instructions ──────────────────────
echo.
echo  =====================================================================
echo   OVNEX Desktop Wallet requires Node.js to run.
echo  =====================================================================
echo.
echo  Please do ONE of the following:
echo.
echo  Option A — Install Node.js (recommended):
echo    1. Download from: https://nodejs.org  (LTS version)
echo    2. Run this .bat file again after installation
echo.
echo  Option B — Use ovnex-wallet-cli directly:
echo    1. Download from GitHub Releases:
echo       https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases
echo    2. Run: ovnex-wallet-cli --generate-new-wallet mywallet --daemon-address 172.174.131.15:28081
echo.
echo  Option C — Check Balance Only (browser, read-only):
echo    https://ovnex.io/wallet.html  (balance check only — no seed generation)
echo.
echo  SECURITY NOTE:
echo    Never enter your 25-word seed phrase into any website or online tool.
echo    Your seed phrase should only be used with ovnex-wallet-cli locally.
echo.
echo  Press any key to open the Node.js download page in your browser...
pause >nul
start "" "https://nodejs.org/en/download"

:end
echo.
timeout /t 5 >nul 2>&1
endlocal

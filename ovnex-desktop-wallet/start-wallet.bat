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
        echo     Installing dependencies (first run)...
        npm install >nul 2>&1
    )
    npx electron . 2>nul || node_modules\.bin\electron .
    if %ERRORLEVEL% EQU 0 goto :end
)

REM ── OPTION 2: Edge App Mode (no install needed) ───────────────────────
echo [*] Node.js not found. Launching as browser app (Edge App Mode)...
set WALLET_URL=https://ovnex.io/wallet.html

REM Try Microsoft Edge
set EDGE1="%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
set EDGE2="%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
set EDGE3="%LocalAppData%\Microsoft\Edge\Application\msedge.exe"

for %%E in (%EDGE1% %EDGE2% %EDGE3%) do (
    if exist %%E (
        echo [*] Opening with Microsoft Edge App Mode...
        start "" %%E --app=%WALLET_URL% --window-size=1024,768 --disable-extensions
        goto :end
    )
)

REM ── OPTION 3: Chrome App Mode ─────────────────────────────────────────
set CHROME1="%ProgramFiles%\Google\Chrome\Application\chrome.exe"
set CHROME2="%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
set CHROME3="%LocalAppData%\Google\Chrome\Application\chrome.exe"

for %%C in (%CHROME1% %CHROME2% %CHROME3%) do (
    if exist %%C (
        echo [*] Opening with Chrome App Mode...
        start "" %%C --app=%WALLET_URL% --window-size=1024,768
        goto :end
    )
)

REM ── OPTION 4: Default browser fallback ───────────────────────────────
echo [*] Opening OVNEX Wallet in default browser...
echo     For best experience, install Microsoft Edge or Google Chrome.
start "" %WALLET_URL%

:end
echo.
echo  OVNEX Wallet is running.
echo  URL: https://ovnex.io/wallet.html
echo.
echo  TIP: In Chrome/Edge, click the install icon (top-right of address bar)
echo       to install OVNEX Wallet as a standalone desktop app (PWA).
echo.
timeout /t 5 >nul 2>&1
endlocal

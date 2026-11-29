@echo off
title OVNEX Desktop Wallet
cd /d "%~dp0"

where node >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Node.js not found. Download from https://nodejs.org/
    pause & exit /b 1
)
where npm >nul 2>&1
if %ERRORLEVEL% NEQ 0 ( where npx >nul 2>&1 )

if not exist "node_modules\electron" (
    echo Installing dependencies (first run, please wait)...
    npm install
)

echo Starting OVNEX Desktop Wallet...
npx electron . 2>nul || node_modules\.bin\electron .

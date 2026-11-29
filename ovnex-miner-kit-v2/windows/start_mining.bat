@echo off
setlocal enabledelayedexpansion
title OVNEX CPU Miner
chcp 65001 >nul 2>&1

echo.
echo  =========================================
echo   OVNEX (OVNX) CPU Miner - Windows x64
echo   Pool: 172.174.131.15:3333
echo   Algorithm: RandomX (CPU-only)
echo  =========================================
echo.

REM ── STEP 1: Get wallet address ─────────────────────────────────────────
IF "%~1"=="" (
    set /p WALLET_ADDR=Enter your OVNEX wallet address (starts with Wt): 
) ELSE (
    set WALLET_ADDR=%~1
)

IF "%WALLET_ADDR%"=="" (
    echo ERROR: Wallet address cannot be empty.
    echo Visit https://ovnex.io/wallet.html to create a free wallet.
    pause
    exit /b 1
)

REM ── STEP 2: Check for xmrig.exe — auto-download if missing ────────────
set XMRIG="%~dp0xmrig.exe"
IF NOT EXIST %XMRIG% (
    echo.
    echo [*] xmrig.exe not found. Auto-downloading XMRig 6.22.2...
    echo     This is a one-time download (~3 MB).
    echo.

    REM Try PowerShell download (Windows 7+)
    where powershell >nul 2>&1
    IF %ERRORLEVEL% EQU 0 (
        powershell -NoProfile -Command ^
            "$url='https://github.com/xmrig/xmrig/releases/download/v6.22.2/xmrig-6.22.2-msvc-win64.zip';" ^
            "$out='%~dp0xmrig_tmp.zip';" ^
            "Write-Host 'Downloading XMRig...';" ^
            "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12;" ^
            "(New-Object Net.WebClient).DownloadFile($url,$out);" ^
            "Write-Host 'Extracting...';" ^
            "Expand-Archive -Path $out -DestinationPath '%~dp0xmrig_tmp' -Force;" ^
            "Copy-Item '%~dp0xmrig_tmp\xmrig-6.22.2\xmrig.exe' '%~dp0xmrig.exe' -Force;" ^
            "Remove-Item $out -Force;" ^
            "Remove-Item '%~dp0xmrig_tmp' -Recurse -Force;" ^
            "Write-Host 'XMRig ready.'"
        IF NOT EXIST %XMRIG% (
            echo ERROR: Download failed. Please manually download xmrig.exe from:
            echo   https://github.com/xmrig/xmrig/releases/download/v6.22.2/xmrig-6.22.2-msvc-win64.zip
            echo Extract xmrig.exe into this folder and run again.
            pause
            exit /b 1
        )
        echo [OK] XMRig downloaded and ready.
    ) ELSE (
        echo ERROR: PowerShell not found. Please manually download xmrig.exe from:
        echo   https://github.com/xmrig/xmrig/releases/download/v6.22.2/xmrig-6.22.2-msvc-win64.zip
        pause
        exit /b 1
    )
)

REM ── STEP 3: Thread count ───────────────────────────────────────────────
IF "%~2"=="" (
    set /p THREADS=CPU threads to use [default=1, max=%NUMBER_OF_PROCESSORS%]: 
    IF "!THREADS!"=="" set THREADS=1
) ELSE (
    set THREADS=%~2
)

echo.
echo  [START] Mining OVNX...
echo   Wallet : %WALLET_ADDR%
echo   Pool   : 172.174.131.15:3333
echo   Threads: %THREADS%
echo   Press CTRL+C to stop.
echo.

REM ── STEP 4: Start mining ──────────────────────────────────────────────
%XMRIG% ^
  -o 172.174.131.15:3333 ^
  -u "%WALLET_ADDR%" ^
  -p "OVNEX-Win" ^
  -a rx/0 ^
  --threads %THREADS% ^
  --donate-level 0 ^
  --http-host 127.0.0.1 ^
  --http-port 3334 ^
  --keepalive ^
  --retry-pause 10 ^
  --no-color

pause
endlocal

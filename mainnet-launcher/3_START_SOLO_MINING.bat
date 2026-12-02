@echo off
title OVNEX Solo CPU Miner — ovnex-miner
color 0E

echo.
echo  ============================================================
echo   OVNEX Solo CPU Miner
echo   Algorithm   : RandomX (CPU-only, ASIC-resistant)
echo   Block time  : 60 seconds
echo   Dev fee     : 5%% (protocol-enforced, not miner fee)
echo   Your reward : 95%% of each block found
echo  ============================================================
echo.
echo  PREREQUISITES:
echo    1. ovnexd must be running (1_START_SEED_NODE.bat)
echo    2. Chain must be fully synced
echo    3. Set your wallet address below (MINING_ADDRESS)
echo.

REM ================================================================
REM  SET YOUR MINING ADDRESS HERE (copy from wallet "address" command)
REM  Replace the placeholder with your real ovnx... address
REM ================================================================
set MINING_ADDRESS=REPLACE_WITH_YOUR_OVNX_ADDRESS

REM === Paths ===
set OVNEX_DIR=%~dp0
set MINER=%OVNEX_DIR%ovnex-miner.exe
set RPC_HOST=127.0.0.1
set RPC_PORT=28081

REM Detect CPU core count for thread suggestion
for /f "tokens=2 delims==" %%i in ('wmic cpu get NumberOfLogicalProcessors /value 2^>nul ^| findstr "="') do set CPU_CORES=%%i
if not defined CPU_CORES set CPU_CORES=4

REM Use 75%% of cores (round down, minimum 1)
set /a MINING_THREADS=%CPU_CORES% * 3 / 4
if %MINING_THREADS% LSS 1 set MINING_THREADS=1

REM Check binary
if not exist "%MINER%" (
    echo [ERROR] ovnex-miner.exe not found in %OVNEX_DIR%
    echo.
    echo  Copy ovnex-miner.exe from the GitHub Actions artifact into:
    echo  %OVNEX_DIR%
    echo.
    pause
    exit /b 1
)

REM Check address is set
if "%MINING_ADDRESS%"=="REPLACE_WITH_YOUR_OVNX_ADDRESS" (
    echo [ERROR] Mining address not set!
    echo.
    echo  Edit this file and set MINING_ADDRESS to your ovnx... wallet address.
    echo  Open 2_OPEN_FOUNDER_WALLET.bat and type "address" to get your address.
    echo.
    pause
    exit /b 1
)

echo [INFO] Mining to   : %MINING_ADDRESS%
echo [INFO] Node RPC    : %RPC_HOST%:%RPC_PORT%
echo [INFO] CPU cores   : %CPU_CORES% detected
echo [INFO] Threads     : %MINING_THREADS% (75%% of cores)
echo.
echo  Press Ctrl+C to stop mining.
echo.

"%MINER%" ^
    --start-mining "%MINING_ADDRESS%" ^
    --mining-threads %MINING_THREADS% ^
    --rpc-login "" ^
    127.0.0.1:%RPC_PORT%

echo.
echo [INFO] Miner exited.
pause

@echo off
title OVNEX Seed Node — ovnexd
color 0B

echo.
echo  ============================================================
echo   OVNEX Seed Node / Full Node Launcher
echo   P2P Port : 28080
echo   RPC Port : 28081
echo   ZMQ Port : 28082
echo  ============================================================
echo.

REM === Binary path — update after mainnet binary download ===
set OVNEX_DIR=%~dp0
set OVNEXD=%OVNEX_DIR%ovnexd.exe
set DATA_DIR=%APPDATA%\ovnex-mainnet
set LOG_FILE=%OVNEX_DIR%ovnexd.log

REM Check binary exists
if not exist "%OVNEXD%" (
    echo [ERROR] ovnexd.exe not found in %OVNEX_DIR%
    echo.
    echo  Copy ovnexd.exe from the GitHub Actions artifact into:
    echo  %OVNEX_DIR%
    echo.
    pause
    exit /b 1
)

REM Create data directory
if not exist "%DATA_DIR%" mkdir "%DATA_DIR%"

echo [INFO] Starting ovnexd...
echo [INFO] Data dir : %DATA_DIR%
echo [INFO] Log file : %LOG_FILE%
echo [INFO] P2P      : 0.0.0.0:28080
echo [INFO] RPC      : 127.0.0.1:28081
echo.
echo  Press Ctrl+C to stop the node.
echo.

"%OVNEXD%" ^
    --data-dir "%DATA_DIR%" ^
    --log-file "%LOG_FILE%" ^
    --log-level 1 ^
    --p2p-bind-ip 0.0.0.0 ^
    --p2p-bind-port 28080 ^
    --rpc-bind-ip 127.0.0.1 ^
    --rpc-bind-port 28081 ^
    --zmq-rpc-bind-port 28082 ^
    --out-peers 32 ^
    --in-peers 32 ^
    --no-igd ^
    --max-concurrency 2

echo.
echo [INFO] ovnexd exited.
pause

@echo off
title OVNEX Founder Wallet — ovnex-wallet-cli
color 0A

echo.
echo  ============================================================
echo   OVNEX Wallet CLI — Founder / Dev Fund Wallet
echo   RPC connect : 127.0.0.1:28081
echo  ============================================================
echo.
echo  IMPORTANT: Start the node (1_START_SEED_NODE.bat) first
echo  and wait for it to sync before opening the wallet.
echo.

REM === Paths ===
set OVNEX_DIR=%~dp0
set WALLET_CLI=%OVNEX_DIR%ovnex-wallet-cli.exe
set WALLET_DIR=%USERPROFILE%\Documents\OVNEX_Wallets
set WALLET_FILE=%WALLET_DIR%\founder_wallet

if not exist "%WALLET_CLI%" (
    echo [ERROR] ovnex-wallet-cli.exe not found in %OVNEX_DIR%
    echo.
    echo  Copy ovnex-wallet-cli.exe from the GitHub Actions artifact into:
    echo  %OVNEX_DIR%
    echo.
    pause
    exit /b 1
)

if not exist "%WALLET_DIR%" mkdir "%WALLET_DIR%"

REM If wallet file doesn't exist, offer to create it
if not exist "%WALLET_FILE%" (
    echo  [!] No founder wallet found at:
    echo      %WALLET_FILE%
    echo.
    echo  Options:
    echo    [1] Create a new wallet
    echo    [2] Restore from seed phrase (from GIZLI_KURUCU_CUZDAN_SEED.txt^)
    echo.
    set /p CHOICE="Enter choice (1 or 2): "
    if "!CHOICE!"=="2" (
        echo.
        echo  Open GIZLI_KURUCU_CUZDAN_SEED.txt and have the 25-word seed ready.
        echo.
        "%WALLET_CLI%" ^
            --restore-deterministic-wallet ^
            --wallet-file "%WALLET_FILE%" ^
            --daemon-address 127.0.0.1:28081 ^
            --log-level 0
    ) else (
        "%WALLET_CLI%" ^
            --generate-new-wallet "%WALLET_FILE%" ^
            --daemon-address 127.0.0.1:28081 ^
            --log-level 0
    )
) else (
    echo [INFO] Opening existing wallet: %WALLET_FILE%
    echo.
    "%WALLET_CLI%" ^
        --wallet-file "%WALLET_FILE%" ^
        --daemon-address 127.0.0.1:28081 ^
        --log-level 0
)

echo.
echo [INFO] Wallet CLI exited.
pause

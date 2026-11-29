@echo off
REM ═══════════════════════════════════════════════════════════════════════
REM  OVNEX (OVNX) — Windows Cüzdan Oluşturucu
REM  OVNEX node'unu kurar ve yeni cüzdan oluşturur.
REM  Kullanım: create_wallet.bat [cuzdan_adi]
REM ═══════════════════════════════════════════════════════════════════════

setlocal enabledelayedexpansion
set WALLET_NAME=%~1
if "%WALLET_NAME%"=="" set WALLET_NAME=ovnex_wallet

echo.
echo  OVNEX (OVNX) - Cuzdan Olusturucu (Windows)
echo.

REM ── Node kurulu mu kontrol (WSL gerekli: ovnex-wallet-cli Linux binary) ──
where wsl >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo HATA: WSL gerekli ama kurulu degil.
    echo.
    echo KURULUM:
    echo   1. Yonetici olarak PowerShell acin ve calistirin:
    echo      wsl --install -d Ubuntu-22.04
    echo   2. Yeniden baslatin, Ubuntu kullanici adini belirleyin.
    echo   3. Bu scripti tekrar calistirin.
    echo.
    pause
    exit /b 1
)

echo WSL bulundu. OVNEX Linux cuzdani WSL icinde olusturulacak...
echo.
echo Adimlar:
echo   1. Binary indirilir: GitHub Release v1.2.3 ^(~36 MB^)
echo   2. Yeni cuzdan olusturulur - sifre belirleyin
echo   3. 25 kelimelik seed'i KAGIDA YAZIN - kurtarma anahtari!
echo   4. 'W' ile baslayan adresiniz mining'de kullanilir.
echo.
wsl -e bash -c "mkdir -p ~/ovnex-kit && cd ~/ovnex-kit && if [ ! -x ovnex-wallet-cli ]; then wget -q --show-progress -O ovnex.tar.gz https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases/download/v1.2.3/ovnex-linux-x64-v1.2.3.tar.gz 2>&1 && tar xzf ovnex.tar.gz && rm ovnex.tar.gz && find . -name 'ovnex-wallet-cli' -type f -exec cp {} ./ovnex-wallet-cli \; && chmod +x ovnex-wallet-cli; fi && LIB=\$(dirname \$PWD/ovnex-wallet-cli)/lib && [ -d lib ] && export LD_LIBRARY_PATH=\$PWD/lib:\$LD_LIBRARY_PATH; ./ovnex-wallet-cli --generate-new-wallet ~/ovnex-kit/%WALLET_NAME% --daemon-address 172.174.131.15:28081 --trusted-daemon"

echo.
echo  Cuzdan dosyalari: WSL icinde ~/ovnex-kit/%WALLET_NAME%[.keys]
echo  Erisim: wsl -e bash -c "cd ~/ovnex-kit && ./ovnex-wallet-cli --wallet-file %WALLET_NAME%"
echo.
pause

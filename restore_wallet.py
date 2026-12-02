import subprocess
import time
import os
import json
import urllib.request

print("=== Kurucu Cüzdan Yeniden Oluşturuluyor ===")

seed_words = "citadel cavernous sample gnaw morsel onslaught pitched pencil jeans nerves basin jobs macro cunning betting pledge leisure siren zero vessel kettle joking reduce rejoices betting"
wallet_path = "/home/azureuser/ovnex/wallet/founder_v2.wallet"
password = "ovnex2026"
restore_height = "0"

# Mevcut founder wallet'ı yedekle
if os.path.exists("/home/azureuser/ovnex/wallet/founder.wallet"):
    subprocess.run(["cp", "/home/azureuser/ovnex/wallet/founder.wallet", 
                   "/home/azureuser/ovnex/wallet/founder.wallet.bak"])
    print("Mevcut founder.wallet yedeklendi")

# expect kullanarak interaktif restore
# Önce expect kurulu mu kontrol et
r = subprocess.run(["which", "expect"], capture_output=True, text=True)
if r.returncode != 0:
    # expect yok - script dosyası yaklaşımı
    print("expect bulunamadı, pipe yaklaşımı deneniyor...")
    
    # wallet-cli ile interaktif restore
    # Input için: restore yolu, şifre, şifre onayla, seed, restore height
    input_text = f"""{wallet_path}
{password}
{password}
{seed_words}
{restore_height}
n
exit
"""
    cmd = [
        "/home/azureuser/ovnex/bin/ovnex-wallet-cli",
        "--daemon-address", "127.0.0.1:28081",
        "--restore-deterministic-wallet",
        "--generate-new-wallet", wallet_path,
        "--trusted-daemon",
        "--non-interactive"
    ]
    print("Command:", " ".join(cmd))
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    output, _ = proc.communicate(input=input_text, timeout=120)
    print("OUTPUT:", output[:3000])
else:
    print("expect mevcut:", r.stdout.strip())
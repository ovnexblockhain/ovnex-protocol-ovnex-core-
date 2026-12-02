import subprocess
import time
import os

print("=== Yeni Cüzdan Oluşturuluyor ===")

# Önce eski süreçleri öldür
subprocess.run(["pkill", "-f", "wallet-rpc"], capture_output=True)
subprocess.run(["pkill", "-f", "wallet-cli"], capture_output=True)
time.sleep(2)

wallet_path = "/home/azureuser/ovnex/wallet/new_founder.wallet"

# wallet-rpc ile yeni cüzdan oluştur
# Önce wallet-rpc'yi başlat (--generate-from-keys ile)
# Ama önce seed'den restore yolunu deneyelim

# Input: wallet path, password, password confirm, seed, restore height
seed = "citadel cavernous sample gnaw morsel onslaught pitched pencil jeans nerves basin jobs macro cunning betting pledge leisure siren zero vessel kettle joking reduce rejoices betting"

# --restore-deterministic-wallet ile pipe input
input_data = f"{wallet_path}\novnex2026\novnex2026\n{seed}\n0\n"

cmd = [
    "/home/azureuser/ovnex/bin/ovnex-wallet-cli",
    "--daemon-address", "127.0.0.1:28081",
    "--restore-deterministic-wallet",
    "--generate-new-wallet", wallet_path,
    "--trusted-daemon",
    "--password", "ovnex2026",
    "--electrum-seed", seed,
    "--restore-height", "0",
    "--non-interactive"
]

print("CMD:", " ".join(cmd))
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, 
                        stderr=subprocess.STDOUT, text=True)
try:
    output, _ = proc.communicate(input=input_data, timeout=60)
    print("Output:", output[:2000])
except subprocess.TimeoutExpired:
    print("Timeout - process still running, sending exit...")
    proc.communicate(input="exit\n", timeout=10)
except Exception as e:
    print("Error:", e)

# Dosya oluştu mu?
if os.path.exists(wallet_path + ".keys"):
    print(f"SUCCESS: {wallet_path}.keys created ({os.path.getsize(wallet_path + '.keys')} bytes)")
else:
    print("FAILED: wallet file not created")
    # wallet-cli help'i göster
    r = subprocess.run(["/home/azureuser/ovnex/bin/ovnex-wallet-cli", "--help"], 
                      capture_output=True, text=True)
    # restore flags
    lines = [l for l in r.stdout.split("\n") if "restore" in l.lower() or "seed" in l.lower() or "electrum" in l.lower()]
    print("Restore-related flags:", "\n".join(lines))
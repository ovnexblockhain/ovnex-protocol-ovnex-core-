import subprocess
import time
import os

print("=== Non-interactive wallet restore ===")

# Önce süreçleri öldür
subprocess.run(["pkill", "-f", "wallet-rpc"], capture_output=True)
subprocess.run(["pkill", "-f", "wallet-cli"], capture_output=True)
time.sleep(2)

seed = "citadel cavernous sample gnaw morsel onslaught pitched pencil jeans nerves basin jobs macro cunning betting pledge leisure siren zero vessel kettle joking reduce rejoices betting"
wallet_path = "/home/azureuser/ovnex/wallet/founder_restored.wallet"

cmd = [
    "/home/azureuser/ovnex/bin/ovnex-wallet-cli",
    "--daemon-address", "127.0.0.1:28081",
    "--restore-deterministic-wallet",
    "--generate-new-wallet", wallet_path,
    "--trusted-daemon",
    "--password", "ovnex2026",
    "--electrum-seed", seed,
    "--restore-height", "0"
]

print("Starting wallet restore...")
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, 
                        stderr=subprocess.STDOUT, text=True)

# After --electrum-seed and --restore-height are given, it may still ask for confirmation
# Just send empty lines / "exit"
time.sleep(15)  # wallet open

# Check if wallet was created
if os.path.exists(wallet_path + ".keys"):
    print(f"Keys file created! ({os.path.getsize(wallet_path + '.keys')} bytes)")
    # Try to get output
    proc.stdin.write("exit\n")
    proc.stdin.flush()
    time.sleep(2)
    output = proc.stdout.read(5000)
    print("Output so far:", output)
    proc.kill()
else:
    print("Keys file NOT yet created")
    # Maybe it's waiting for input
    proc.stdin.write("\n")
    proc.stdin.flush()
    time.sleep(3)
    proc.stdin.write("exit\n")
    proc.stdin.flush()
    output, _ = proc.communicate(timeout=30)
    print("Full output:", output[:3000])
    
    if os.path.exists(wallet_path + ".keys"):
        print(f"Keys file created after exit! ({os.path.getsize(wallet_path + '.keys')} bytes)")
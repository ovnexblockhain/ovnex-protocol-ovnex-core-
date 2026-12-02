import subprocess

# monero kütüphanesi var mı?
r = subprocess.run(["pip3", "show", "monero"], capture_output=True, text=True)
print("monero lib:", r.returncode, r.stdout[:100])

# Alternatif: seed decode için basit yöntem
# Monero seed = 25 words where last word is checksum
# Each word maps to an index (0-1625)
# 25 words → 24 words (last is checksum) → 192 bits (24 * 8 bits) → actually 256 bits

# Farklı yöntem: wallet-cli'dan spend key'i al
# expect ile wallet'ı aç ve spendkey komutunu çalıştır

# founders_v5 wallet artık "ask-password never" ile kayıtlı (bir önceki çalışmada kaydedildi)
# Tekrar aç ve spend key al
result = subprocess.run(
    ["/home/azureuser/ovnex/bin/ovnex-wallet-cli",
     "--daemon-address", "127.0.0.1:28081",
     "--wallet-file", "/home/azureuser/ovnex/wallet/founder_v5.wallet",
     "--password", "simple",
     "--trusted-daemon"],
    input="spendkey\nexit\n",
    capture_output=True, text=True, timeout=60
)
print("STDOUT:", result.stdout[:3000])
print("STDERR:", result.stderr[:1000])
import paramiko, time, os

PEM   = r"C:\Ovnex_Blockhain\ovnex_key.pem"
HOST  = "172.174.131.15"
USER  = "azureuser"
BDIR  = r"C:\Ovnex_Blockhain\mainnet-launcher"

def conn():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, 22, USER, pkey=paramiko.RSAKey.from_private_key_file(PEM), timeout=15)
    return c

def run(ssh, cmd, timeout=60):
    _, so, se = ssh.exec_command(cmd, timeout=timeout, get_pty=False)
    out = so.read().decode("utf-8","replace").strip()
    err = se.read().decode("utf-8","replace").strip()
    return out, err

def sudo_run(ssh, cmd, timeout=120):
    return run(ssh, "sudo bash -c \"%s\"" % cmd.replace('"','\\"'), timeout)

ssh = conn()
print("[OK] Baglandi")

# 1) OS kesin kontrol
out,_ = run(ssh, ". /etc/os-release && echo $VERSION_ID")
os_ver = out.strip().strip('"')
print("OS version: " + os_ver)

# 2) Eksik lib kontrol
out,_ = run(ssh, "dpkg -l libboost-thread1.74.0 libboost-regex1.74.0 libboost-serialization1.74.0 libboost-chrono1.74.0 libboost-program-options1.74.0 2>/dev/null | grep '^ii' | awk '{print $2}'")
print("Kurulu boost libs:\n" + out)

# 3) Eksik olanlar kurulacak
missing,_ = run(ssh, "dpkg -l libboost-thread1.74.0 2>/dev/null | grep '^ii' || echo MISSING")
if "MISSING" in missing:
    print("Eksik boost kuruluyor...")
    out2,err2 = sudo_run(ssh,
        "DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "
        "libboost-thread1.74.0 libboost-regex1.74.0 "
        "libboost-serialization1.74.0 libboost-chrono1.74.0 "
        "libboost-program-options1.74.0 2>&1 | tail -3", timeout=120)
    print(out2 or err2)
else:
    print("Boost lib tamam")

# 4) Diger lib kontrol
out3,_ = run(ssh, "dpkg -l libzmq5 libsodium23 libssl3 libreadline8 libunbound8 libhidapi-libusb0 2>/dev/null | grep '^ii' | awk '{print $2}' | tr '\n' ' '")
print("Diger liblar: " + out3)

missing2,_ = run(ssh, "dpkg -l libzmq5 libsodium23 libunbound8 libhidapi-libusb0 2>/dev/null | grep -c '^ii' || echo 0")
if int(missing2.strip() or "0") < 4:
    print("Eksik paketler kuruluyor...")
    out4,err4 = sudo_run(ssh,
        "DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "
        "libzmq5 libsodium23 libssl3 libreadline8 "
        "libunbound8 libhidapi-libusb0 curl wget screen 2>&1 | tail -3", timeout=120)
    print(out4 or err4)

# 5) Swap
out5,_ = run(ssh, "swapon --show 2>/dev/null | wc -l")
if int(out5.strip() or "0") <= 1:
    print("4GB swap olusturuluyor...")
    cmds = [
        "fallocate -l 4G /swapfile || dd if=/dev/zero of=/swapfile bs=1M count=4096 status=none",
        "chmod 600 /swapfile",
        "mkswap /swapfile -q",
        "swapon /swapfile",
        "grep -q swapfile /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab"
    ]
    for c in cmds:
        sudo_run(ssh, c, timeout=120)
    out6,_ = run(ssh, "free -h | awk '/^Swap/{print $2}'")
    print("Swap: " + out6)
else:
    print("Swap mevcut")

# 6) Dizinler
run(ssh, "mkdir -p ~/ovnex/bin ~/ovnex/node1 ~/ovnex/node2 ~/ovnex/logs ~/ovnex/wallet ~/ovnex/lib")
print("Dizinler OK")

# 7) Binary yukle
print("ovnexd yukleniyor...")
sftp = ssh.open_sftp()
for fname in ["ovnexd", "ovnex-wallet-cli"]:
    lp = os.path.join(BDIR, fname)
    if not os.path.exists(lp):
        lp2 = os.path.join(BDIR, "linux-v1.0.0", fname)
        if os.path.exists(lp2): lp = lp2
    if os.path.exists(lp):
        mb = os.path.getsize(lp)//1024//1024
        rp = "/home/%s/ovnex/bin/%s" % (USER, fname)
        print("  Yukleniyor: %s (%dMB)..." % (fname, mb))
        sftp.put(lp, rp)
        sftp.chmod(rp, 0o755)
        print("  [OK] %s" % fname)
sftp.close()

# 8) ldd kontrol
out_ldd,_ = run(ssh, "ldd ~/ovnex/bin/ovnexd 2>&1 | grep 'not found' || echo 'TUM_LIBLAR_OK'")
print("ldd: " + out_ldd[:200])

# 9) Versiyon test
out_ver,err_ver = run(ssh, "~/ovnex/bin/ovnexd --version 2>&1 || echo 'BUS_ERROR'")
print("ovnexd --version: " + (out_ver or err_ver)[:100])

ssh.close()
print("[DONE] Adim 1 tamamlandi")

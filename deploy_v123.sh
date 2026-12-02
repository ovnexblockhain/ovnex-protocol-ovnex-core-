#!/bin/bash
set -e

# Binary Azure'a kopyala
echo "Binary Azure'a kopyalanıyor..."
scp -i /tmp/ovnex_key.pem -o StrictHostKeyChecking=no /tmp/ovnex-linux-x64-v1.2.3.tar.gz azureuser@172.174.131.15:/tmp/

echo "Azure'da deploy scripti çalıştırılıyor..."
ssh -i /tmp/ovnex_key.pem -o StrictHostKeyChecking=no azureuser@172.174.131.15 << 'AZURE_SCRIPT'
set -e
echo "=== v1.2.3 Deploy Başlıyor ==="

# Servisleri durdur
echo "Servisler durduruluyor..."
sudo systemctl stop ovnex-node1 ovnex-node2 2>/dev/null || true
sleep 3

# Mevcut binary backup
echo "Backup alınıyor..."
cp /home/azureuser/ovnex/bin/ovnexd /home/azureuser/ovnex/bin/ovnexd.v1.2.2.bak 2>/dev/null || true
cp /home/azureuser/ovnex/bin/ovnex-wallet-cli /home/azureuser/ovnex/bin/ovnex-wallet-cli.v1.2.2.bak 2>/dev/null || true
cp /home/azureuser/ovnex/bin/ovnex-wallet-rpc /home/azureuser/ovnex/bin/ovnex-wallet-rpc.v1.2.2.bak 2>/dev/null || true

# Yeni binary'yi çıkart
echo "v1.2.3 binary çıkartılıyor..."
mkdir -p /tmp/v123_extract
cd /tmp/v123_extract
tar xzf /tmp/ovnex-linux-x64-v1.2.3.tar.gz
ls -la

# Binary'leri kopyala
echo "Binary'ler kopyalanıyor..."
find /tmp/v123_extract -name "ovnexd" -type f -exec cp {} /home/azureuser/ovnex/bin/ovnexd \;
find /tmp/v123_extract -name "ovnex-wallet-cli" -type f -exec cp {} /home/azureuser/ovnex/bin/ovnex-wallet-cli \;
find /tmp/v123_extract -name "ovnex-wallet-rpc" -type f -exec cp {} /home/azureuser/ovnex/bin/ovnex-wallet-rpc \;

chmod +x /home/azureuser/ovnex/bin/ovnexd
chmod +x /home/azureuser/ovnex/bin/ovnex-wallet-cli 2>/dev/null || true
chmod +x /home/azureuser/ovnex/bin/ovnex-wallet-rpc 2>/dev/null || true

echo "Binary version:"
/home/azureuser/ovnex/bin/ovnexd --version 2>/dev/null || echo "version check failed"

# Servisleri başlat
echo "Servisler başlatılıyor..."
sudo systemctl start ovnex-node1 ovnex-node2
sleep 10

# Durum kontrol
python3 /tmp/height_check.py
echo "=== Deploy Tamamlandı ==="
AZURE_SCRIPT
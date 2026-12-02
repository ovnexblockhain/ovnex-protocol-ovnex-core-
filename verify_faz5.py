#!/usr/bin/env python3
import paramiko, json, sys

with open('C:/Ovnex_Blockhain/.ovnex_secrets.json', encoding='utf-8') as f:
    S = json.load(f)

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pem = paramiko.RSAKey.from_private_key_file(S['azure_seed_node']['pem_key'])
ssh.connect(S['azure_seed_node']['host'], port=22, username='azureuser', pkey=pem, timeout=30)

def run(cmd):
    _, out, err = ssh.exec_command(cmd, timeout=60)
    return out.read().decode(errors='replace').strip()

print('--- Servis Durumu ---')
print(run('sudo systemctl is-active ovnex-node1 ovnex-node2 ovnex-telemetry ovnex-stratum-pool'))

print('\n--- Portlar ---')
print(run("ss -tlnp | grep -E '22|28080|28081|3333|8080'"))

print('\n--- Zincir ---')
print(run('curl -s http://127.0.0.1:28081/get_height 2>/dev/null'))

print('\n--- Stratum Pool Log ---')
print(run('journalctl -u ovnex-stratum-pool --no-pager -n 5 2>/dev/null'))

print('\n--- UFW ---')
print(run('sudo ufw status'))

print('\n--- Telemetri Son Log ---')
print(run('journalctl -u ovnex-telemetry --no-pager -n 3 2>/dev/null'))

ssh.close()

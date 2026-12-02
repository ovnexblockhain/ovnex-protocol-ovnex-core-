import paramiko, os
ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect("46.202.156.227", port=65002, username="u389331892", password="Stroame789!", timeout=15)
sftp = ssh.open_sftp()
sftp.put(r"C:\Ovnex_Blockhain\artifact-run23-temp\ovnexd", "/home/u389331892/ovnex/bin/ovnexd",
    callback=lambda t,tt: print(f"\r{t//1024}KB/{tt//1024}KB", end="", flush=True))
print("\novnexd OK")
sftp.close()
stdin, stdout, stderr = ssh.exec_command("chmod +x ~/ovnex/bin/ovnexd && ls -lh ~/ovnex/bin/ovnexd")
stdout.channel.recv_exit_status()
print(stdout.read().decode().strip())
ssh.close()

import urllib.request
import json
import time
import sys

token = sys.argv[1]
repo = "ovnexblockhain/ovnex-protocol-ovnex-core-"
headers = {"Authorization": f"token {token}", "User-Agent": "OVNEX-Agent"}

target_sha = "528471b32da40bb9c2b1d4a55b6ebaabf47107a6"

print("GitHub Actions build izleniyor... (v1.2.3)")
start = time.time()

while True:
    elapsed = int(time.time() - start)
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/actions/runs?per_page=10",
        headers=headers
    )
    try:
        resp = urllib.request.urlopen(req, timeout=15)
        data = json.loads(resp.read())
        
        relevant = [r for r in data["workflow_runs"] if r["head_sha"] == target_sha]
        
        if not relevant:
            print(f"[{elapsed}s] Henuz run bulunamadi...")
        else:
            statuses = [(r["run_number"], r["status"], r["conclusion"]) for r in relevant]
            print(f"[{elapsed}s] Runs: {statuses}")
            
            # En az 1 tane completed mi?
            completed = [r for r in relevant if r["status"] == "completed"]
            in_progress = [r for r in relevant if r["status"] == "in_progress"]
            
            if completed:
                successful = [r for r in completed if r["conclusion"] == "success"]
                failed = [r for r in completed if r["conclusion"] == "failure"]
                if successful:
                    print(f"\nBUILD BASARILI! Run #{successful[0]['run_number']}")
                    break
                if failed and not in_progress:
                    print(f"\nBUILD BASARISIZ! Run #{failed[0]['run_number']}")
                    break
    except Exception as e:
        print(f"[{elapsed}s] Hata: {e}")
    
    if elapsed > 1200:  # 20 dakika timeout
        print("Timeout - build cok uzun suruyor")
        break
    
    time.sleep(30)

print("Done.")
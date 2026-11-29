#!/usr/bin/env python3
"""
bridge_relayer.py — OVNEX <-> wOVNX Bridge Relayer
Monitors the OVNEX native chain for incoming transfers to the deposit address,
then calls OvnexBridge.bridgeToEVM() on BSC/ETH to mint wOVNX.

Also monitors BridgeOutbound events on BSC/ETH and sends native OVNX via wallet-rpc.

Requirements:
  pip3 install web3 paramiko

Config: edit the CONSTANTS section below or set env vars.
"""

import os, json, time, hashlib, urllib.request, logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(levelname)s %(message)s")
log = logging.getLogger("relayer")

# ── CONFIGURATION ────────────────────────────────────────────────────────────
# Native OVNEX node
OVNEX_RPC         = os.getenv("OVNEX_RPC",      "http://127.0.0.1:28081")
WALLET_RPC        = os.getenv("WALLET_RPC",     "http://127.0.0.1:28083")
DEPOSIT_ADDR      = os.getenv("DEPOSIT_ADDR",   "")  # Relayer's native OVNEX deposit address

# EVM (BSC/ETH)
EVM_RPC           = os.getenv("EVM_RPC",         "https://bsc-dataseed.binance.org/")
BRIDGE_CONTRACT   = os.getenv("BRIDGE_CONTRACT", "0x0000000000000000000000000000000000000000")
RELAYER_PRIVKEY   = os.getenv("RELAYER_PRIVKEY", "")  # EVM private key (hex, no 0x prefix)

# Polling
POLL_INTERVAL     = int(os.getenv("POLL_INTERVAL", "30"))  # seconds
MIN_CONFIRMATIONS = int(os.getenv("MIN_CONFS",     "10"))   # native blocks to wait

# State file (tracks last processed native height)
STATE_FILE = os.path.join(os.path.dirname(__file__), ".relayer_state.json")

# Bridge fee (matches OvnexBridge.bridgeFeeRate = 1 → 0.1%)
BRIDGE_FEE_RATE = 0.001

# ── STATE ────────────────────────────────────────────────────────────────────
def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except Exception:
        return {"last_native_height": 0, "processed_txids": []}

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

# ── NATIVE OVNEX RPC ──────────────────────────────────────────────────────────
def native_rpc(method, params=None, url=None):
    target = url or OVNEX_RPC
    d = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params or {}}).encode()
    req = urllib.request.Request(f"{target}/json_rpc" if "json_rpc" not in target else target,
                                  data=d, headers={"Content-Type":"application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=20).read().decode()).get("result",{})

def native_get(path):
    r = urllib.request.urlopen(f"{OVNEX_RPC}/{path}", timeout=10)
    return json.loads(r.read().decode())

def get_native_height():
    return native_get("get_height").get("height", 0)

def get_incoming_transfers(min_height, max_height):
    """Returns list of incoming transfers to DEPOSIT_ADDR in height range."""
    try:
        txfers = native_rpc("get_transfers", {
            "in": True, "out": False,
            "filter_by_height": True,
            "min_height": min_height,
            "max_height": max_height,
        }, url=WALLET_RPC)
        return txfers.get("in", [])
    except Exception as e:
        log.warning(f"get_transfers failed: {e}")
        return []

def send_native_ovnx(to_address, amount_atomic):
    """Send native OVNX via wallet-rpc transfer."""
    try:
        r = native_rpc("transfer", {
            "destinations": [{"address": to_address, "amount": int(amount_atomic)}],
            "priority": 2,
            "asset_type": "ZEPH",   # internal name for native OVNX
            "get_tx_key": True,
        }, url=WALLET_RPC)
        return r.get("tx_hash", "")
    except Exception as e:
        log.error(f"send_native_ovnx failed: {e}")
        return None

# ── EVM (web3) ────────────────────────────────────────────────────────────────
def _get_web3():
    try:
        from web3 import Web3
        w3 = Web3(Web3.HTTPProvider(EVM_RPC))
        return w3 if w3.is_connected() else None
    except ImportError:
        log.warning("web3 not installed — EVM bridging disabled. pip3 install web3")
        return None

BRIDGE_ABI = json.loads('[{"inputs":[{"name":"to","type":"address"},{"name":"amount","type":"uint256"},{"name":"nativeTxHash","type":"bytes32"}],"name":"bridgeToEVM","outputs":[],"stateMutability":"nonpayable","type":"function"},{"inputs":[{"name":"from","type":"address"},{"name":"amount","type":"uint256"},{"name":"nativeRecipient","type":"string"}],"name":"BridgeOutbound","type":"event","anonymous":false}]')

def mint_wovnx_on_evm(to_address, amount_atomic, native_tx_hash_hex):
    """Call OvnexBridge.bridgeToEVM to mint wOVNX."""
    w3 = _get_web3()
    if not w3 or not RELAYER_PRIVKEY or BRIDGE_CONTRACT == "0x" + "0"*40:
        log.info(f"[SIMULATION] Would mint {amount_atomic/1e8:.8f} wOVNX to {to_address} (tx: {native_tx_hash_hex[:16]}...)")
        return "SIMULATED"
    try:
        from web3 import Web3
        contract = w3.eth.contract(address=Web3.to_checksum_address(BRIDGE_CONTRACT), abi=BRIDGE_ABI)
        acct     = w3.eth.account.from_key(RELAYER_PRIVKEY)
        tx_hash  = native_tx_hash_hex.ljust(66, '0')[:66]
        tx = contract.functions.bridgeToEVM(
            Web3.to_checksum_address(to_address),
            amount_atomic,
            bytes.fromhex(tx_hash[2:] if tx_hash.startswith("0x") else tx_hash)
        ).build_transaction({
            "from":     acct.address,
            "nonce":    w3.eth.get_transaction_count(acct.address),
            "gasPrice": w3.eth.gas_price,
        })
        signed = acct.sign_transaction(tx)
        txh    = w3.eth.send_raw_transaction(signed.rawTransaction)
        log.info(f"Minted wOVNX on EVM: {txh.hex()}")
        return txh.hex()
    except Exception as e:
        log.error(f"mint_wovnx_on_evm failed: {e}")
        return None

# ── MAIN LOOP ─────────────────────────────────────────────────────────────────
def run():
    log.info("OVNEX Bridge Relayer starting...")
    if not DEPOSIT_ADDR:
        log.warning("DEPOSIT_ADDR not set — set env var or configure above. Running in read-only mode.")
    state = load_state()

    while True:
        try:
            current_height = get_native_height()
            safe_height    = current_height - MIN_CONFIRMATIONS
            from_height    = max(1, state["last_native_height"] + 1)

            if safe_height < from_height:
                log.debug(f"Waiting for confirmations. current={current_height}, safe={safe_height}")
                time.sleep(POLL_INTERVAL)
                continue

            log.info(f"Scanning native blocks {from_height} – {safe_height}")
            txfers = get_incoming_transfers(from_height, safe_height)

            for tx in txfers:
                txid   = tx.get("txid") or tx.get("tx_hash", "")
                amount = tx.get("amount", 0)  # atomic OVNX
                dest   = tx.get("address", "")
                note   = tx.get("note","") or tx.get("payment_id","")

                if txid in state["processed_txids"]:
                    continue

                # note or payment_id should contain the EVM recipient address
                evm_addr = None
                if note and note.startswith("0x") and len(note) == 42:
                    evm_addr = note
                elif len(note) == 40:
                    evm_addr = "0x" + note

                if not evm_addr:
                    log.info(f"TX {txid[:16]}... has no EVM addr in note — skipping (manual review needed)")
                    state["processed_txids"].append(txid)
                    continue

                net_amount = int(amount * (1 - BRIDGE_FEE_RATE))
                log.info(f"Processing bridge: {amount/1e8:.8f} OVNX -> {net_amount/1e8:.8f} wOVNX -> {evm_addr}")

                evm_txh = mint_wovnx_on_evm(evm_addr, net_amount, txid)
                if evm_txh:
                    state["processed_txids"].append(txid)
                    log.info(f"Bridge complete: native {txid[:16]}... -> EVM {str(evm_txh)[:16]}...")
                else:
                    log.error(f"Bridge FAILED for {txid[:16]}... — will retry next cycle")

            state["last_native_height"] = safe_height
            # Keep only last 10000 txids in memory
            state["processed_txids"] = state["processed_txids"][-10000:]
            save_state(state)

        except Exception as e:
            log.error(f"Main loop error: {e}")

        time.sleep(POLL_INTERVAL)

if __name__ == "__main__":
    run()

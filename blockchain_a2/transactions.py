import json
from datetime import datetime, timezone
from hash_function.sha256 import sha256
from crypto.signature import sign, verify

FAUCET_AMOUNT = 100
REWARD_AMOUNT = 10
GENESIS_STAKE = 50
SAMPLE_NOTE = "sample"
NO_INPUT_TYPES = ("faucet", "reward", "genesis")
VALID_TYPES = ("faucet", "reward", "genesis", "transfer", "stake", "unstake")


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def canonical_json(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def tx_without_signatures(tx):
    clean_inputs = [
        {"tx_id": inp["tx_id"], "output_index": inp["output_index"]}
        for inp in tx.get("inputs", [])
    ]
    return {
        "type": tx.get("type"),
        "inputs": clean_inputs,
        "outputs": tx.get("outputs", []),
        "note": tx.get("note", ""),
        "timestamp": tx.get("timestamp", ""),
    }


def calculate_tx_id(tx):
    return sha256(canonical_json(tx_without_signatures(tx)))



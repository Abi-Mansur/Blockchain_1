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


def signing_payload(tx):
    refs = [
        {"tx_id": inp["tx_id"], "output_index": inp["output_index"]}
        for inp in tx.get("inputs", [])
    ]
    return canonical_json({
        "type": tx.get("type"),
        "inputs": refs,
        "outputs": tx.get("outputs", []),
        "note": tx.get("note", ""),
    })


def is_positive_whole_number(value):
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def apply_tx_to_utxo(utxo_set, tx):
    for inp in tx.get("inputs", []):
        ref = (inp["tx_id"], inp["output_index"])
        utxo_set.pop(ref, None)
    for idx, out in enumerate(tx.get("outputs", [])):
        utxo_set[(tx["id"], idx)] = {
            "address": out["address"],
            "amount": out["amount"],
            "locked": bool(out.get("locked", False)),
        }


def build_utxo_set(blocks):
    utxo_set = {}
    for block in blocks:
        for tx in block.get("transactions", []):
            apply_tx_to_utxo(utxo_set, tx)
    return utxo_set


def collect_pending_inputs(pending_txs):
    used = set()
    for tx in pending_txs:
        for inp in tx.get("inputs", []):
            used.add((inp["tx_id"], inp["output_index"]))
    return used


def sign_tx_inputs(tx, private_key):
    payload = signing_payload(tx)
    sig = sign(payload, private_key)
    for inp in tx["inputs"]:
        inp["signature"] = sig
    tx["id"] = calculate_tx_id(tx)
    return tx


def create_genesis_tx(validator_address, amount=GENESIS_STAKE):
    tx = {
        "type": "genesis",
        "inputs": [],
        "outputs": [{"address": validator_address, "amount": amount, "locked": True}],
        "note": "genesis stake",
        "timestamp": now_iso(),
    }
    tx["id"] = calculate_tx_id(tx)
    return tx


def create_faucet_tx(receiver_address, amount=FAUCET_AMOUNT):
    tx = {
        "type": "faucet",
        "inputs": [],
        "outputs": [{"address": receiver_address, "amount": amount, "locked": False}],
        "note": "faucet",
        "timestamp": now_iso(),
    }
    tx["id"] = calculate_tx_id(tx)
    return tx


def create_reward_tx(validator_address, amount=REWARD_AMOUNT):
    tx = {
        "type": "reward",
        "inputs": [],
        "outputs": [{"address": validator_address, "amount": amount, "locked": False}],
        "note": "block reward",
        "timestamp": now_iso(),
    }
    tx["id"] = calculate_tx_id(tx)
    return tx


def validate_transaction(tx, utxo_set, pending_txs=None, allow_system=False, expected_sender=None):
    if not isinstance(tx, dict):
        return False, "transaction must be a dictionary"
    tx_type = tx.get("type")
    if tx_type not in VALID_TYPES:
        return False, f"unknown transaction type '{tx_type}'"
    if tx_type in NO_INPUT_TYPES and not allow_system:
        return False, f"users cannot create '{tx_type}' transactions"
    if tx.get("id") != calculate_tx_id(tx):
        return False, "wrong transaction id"
    outputs = tx.get("outputs")
    if not isinstance(outputs, list) or not outputs:
        return False, "transaction must have at least one output"
    output_sum = 0
    for out in outputs:
        if not isinstance(out, dict):
            return False, "invalid output entry"
        if not isinstance(out.get("address"), str) or not out["address"]:
            return False, "output address is missing"
        if not is_positive_whole_number(out.get("amount")):
            return False, "an amount is zero, negative or not a whole number"
        if "locked" in out and not isinstance(out["locked"], bool):
            return False, "output locked flag must be boolean"
        output_sum += out["amount"]
    if tx_type in NO_INPUT_TYPES:
        if tx.get("inputs") != []:
            return False, f"{tx_type} transaction must have no inputs"
        return True, "ok"
    inputs = tx.get("inputs")
    if not isinstance(inputs, list) or not inputs:
        return False, "transaction must have at least one input"
    pending_list = pending_txs or []
    pending_used = collect_pending_inputs(pending_list)
    seen_in_tx = set()
    sender = expected_sender
    input_sum = 0
    locked_spent = 0
    payload = signing_payload(tx)
    for inp in inputs:
        if not isinstance(inp, dict):
            return False, "invalid input entry"
        in_tx_id = inp.get("tx_id")
        out_idx = inp.get("output_index")
        sig = inp.get("signature")
        if not isinstance(in_tx_id, str) or not isinstance(out_idx, int) or isinstance(out_idx, bool) or out_idx < 0:
            return False, "invalid input reference"
        ref = (in_tx_id, out_idx)
        if ref in seen_in_tx:
            return False, "the same output is used twice in one transaction"
        if ref in pending_used:
            return False, "the same output is used twice in two waiting transactions"
        seen_in_tx.add(ref)
        if ref not in utxo_set:
            return False, "input does not exist or is already spent"
        utxo = utxo_set[ref]
        if sender is None:
            sender = utxo["address"]
        elif utxo["address"] != sender:
            return False, "the input does not belong to the sender"
        if tx_type in ("transfer", "stake") and utxo.get("locked", False):
            return False, "a transfer or stake cannot spend a locked output"
        if tx_type == "unstake" and not utxo.get("locked", False):
            return False, "an unstake can only spend locked outputs"
        if not isinstance(sig, str) or not verify(payload, sig, utxo["address"]):
            return False, "wrong signature"
        input_sum += utxo["amount"]
        if utxo.get("locked", False):
            locked_spent += utxo["amount"]
    if input_sum != output_sum:
        return False, "the sum of inputs is not equal to the sum of outputs"
    if tx_type == "unstake":
        total_locked = sum(u["amount"] for u in utxo_set.values() if u.get("locked", False))
        pending_delta = 0
        for ptx in pending_list:
            if ptx.get("type") in ("stake", "unstake"):
                for pinp in ptx.get("inputs", []):
                    pref = (pinp["tx_id"], pinp["output_index"])
                    if pref in utxo_set and utxo_set[pref].get("locked", False):
                        pending_delta -= utxo_set[pref]["amount"]
                for pout in ptx.get("outputs", []):
                    if pout.get("locked", False):
                        pending_delta += pout["amount"]
        locked_created = sum(out["amount"] for out in outputs if out.get("locked", False))
        locked_after = total_locked + pending_delta - locked_spent + locked_created
        if locked_after <= 0:
            return False, "an unstake would leave no locked coins in the system"
    return True, "ok"


def select_utxos(utxo_set, pending, owner_address, target_amount, want_locked=False):
    used = collect_pending_inputs(pending)
    candidates = []
    for ref, utxo in sorted(utxo_set.items()):
        if ref in used:
            continue
        if utxo["address"] == owner_address and bool(utxo.get("locked", False)) == want_locked:
            candidates.append((ref[0], ref[1], utxo))
    selected = []
    total = 0
    for item in candidates:
        selected.append(item)
        total += item[2]["amount"]
        if total >= target_amount:
            break
    return selected, total


def create_transfer_tx(utxo_set, pending, sender_address, sender_private_key, receiver_address, amount, note=SAMPLE_NOTE):
    if not is_positive_whole_number(amount):
        return None, "Rejected: an amount is zero, negative or not a whole number"
    if not receiver_address:
        return None, "Rejected: receiver address is missing"
    selected, total = select_utxos(utxo_set, pending, sender_address, amount, False)
    if total < amount:
        _, locked_total = select_utxos(utxo_set, pending, sender_address, amount, True)
        if total + locked_total >= amount:
            return None, f"Rejected: insufficient available coins ({total} available, {locked_total} locked; locked coins cannot be spent)"
        return None, f"Rejected: insufficient balance ({total} available, tried to send {amount})"
    outputs = [{"address": receiver_address, "amount": amount, "locked": False}]
    change = total - amount
    if change > 0:
        outputs.append({"address": sender_address, "amount": change, "locked": False})
    tx = {
        "type": "transfer",
        "inputs": [{"tx_id": tid, "output_index": idx, "signature": ""} for tid, idx, _ in selected],
        "outputs": outputs,
        "note": note,
        "timestamp": now_iso(),
    }
    sign_tx_inputs(tx, sender_private_key)
    ok, reason = validate_transaction(tx, utxo_set, pending, False, sender_address)
    if not ok:
        return None, f"Rejected: {reason}"
    return tx, "ok"


def create_stake_tx(utxo_set, pending, owner_address, owner_private_key, amount, note=SAMPLE_NOTE):
    if not is_positive_whole_number(amount):
        return None, "Rejected: an amount is zero, negative or not a whole number"
    selected, total = select_utxos(utxo_set, pending, owner_address, amount, False)
    if total < amount:
        return None, f"Rejected: insufficient available balance to stake ({total} available, tried to stake {amount})"
    outputs = [{"address": owner_address, "amount": amount, "locked": True}]
    change = total - amount
    if change > 0:
        outputs.append({"address": owner_address, "amount": change, "locked": False})
    tx = {
        "type": "stake",
        "inputs": [{"tx_id": tid, "output_index": idx, "signature": ""} for tid, idx, _ in selected],
        "outputs": outputs,
        "note": note,
        "timestamp": now_iso(),
    }
    sign_tx_inputs(tx, owner_private_key)
    ok, reason = validate_transaction(tx, utxo_set, pending, False, owner_address)
    if not ok:
        return None, f"Rejected: {reason}"
    return tx, "ok"


def create_unstake_tx(utxo_set, pending, owner_address, owner_private_key, amount, note=SAMPLE_NOTE):
    if not is_positive_whole_number(amount):
        return None, "Rejected: an amount is zero, negative or not a whole number"
    selected, total = select_utxos(utxo_set, pending, owner_address, amount, True)
    if total < amount:
        return None, f"Rejected: insufficient locked coins ({total} locked, tried to unstake {amount})"
    outputs = [{"address": owner_address, "amount": amount, "locked": False}]
    change = total - amount
    if change > 0:
        outputs.append({"address": owner_address, "amount": change, "locked": True})
    tx = {
        "type": "unstake",
        "inputs": [{"tx_id": tid, "output_index": idx, "signature": ""} for tid, idx, _ in selected],
        "outputs": outputs,
        "note": note,
        "timestamp": now_iso(),
    }
    sign_tx_inputs(tx, owner_private_key)
    ok, reason = validate_transaction(tx, utxo_set, pending, False, owner_address)
    if not ok:
        return None, f"Rejected: {reason}"
    return tx, "ok"
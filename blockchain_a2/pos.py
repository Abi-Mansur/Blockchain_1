from datetime import datetime, timezone
from hash_function.sha256 import sha256
from blockchain.merkle import merkle_root
from blockchain.block import calculate_block_hash
from crypto.signature import sign
from blockchain_a2.wallet import format_label, get_private_key
from blockchain_a2.transactions import (
    apply_tx_to_utxo,
    build_utxo_set,
    canonical_json,
    create_genesis_tx,
    create_reward_tx,
    validate_transaction,
)

STARTING_VALIDATOR_NAME = "Victor"


def get_stakes(utxo_set):
    stakes = {}
    for utxo in utxo_set.values():
        if utxo.get("locked", False):
            addr = utxo["address"]
            stakes[addr] = stakes.get(addr, 0) + utxo["amount"]
    return {addr: amt for addr, amt in stakes.items() if amt > 0}


def choose_validator(previous_hash, block_number, utxo_set):
    stakes = get_stakes(utxo_set)
    total_stake = sum(stakes.values())
    if total_stake <= 0:
        raise ValueError("No staked coins in the system")
    seed = int(sha256(f"{previous_hash}{block_number}"), 16)
    ticket = seed % total_stake
    running = 0
    for addr in sorted(stakes.keys()):
        running += stakes[addr]
        if running > ticket:
            return addr
    raise RuntimeError("Validator selection failed")


def unsigned_header(header):
    return {k: v for k, v in header.items() if k != "signature"}


def calculate_pos_block_hash(header):
    return calculate_block_hash(unsigned_header(header))


def create_genesis_block(starting_validator_address):
    genesis_tx = create_genesis_tx(starting_validator_address)
    records = [canonical_json(genesis_tx)]
    header = {
        "index": 0,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "previous_hash": "0" * 64,
        "merkle_root": merkle_root(records),
        "validator": None,
        "signature": None,
    }
    return {
        "header": header,
        "transactions": [genesis_tx],
        "hash": calculate_pos_block_hash(header),
    }


def create_block(state, wallet):
    blocks = state["blocks"]
    previous_block = blocks[-1]
    next_index = len(blocks)
    utxo_before = build_utxo_set(blocks)
    try:
        chosen_addr = choose_validator(previous_block["hash"], next_index, utxo_before)
    except ValueError as err:
        return None, str(err)
    private_key = get_private_key(wallet, chosen_addr)
    if not private_key:
        label = format_label(wallet, chosen_addr)
        return None, f"Cannot create block #{next_index}: it is {label}'s turn, and this wallet does not have the private key"
    reward_tx = create_reward_tx(chosen_addr)
    working_utxo = dict(utxo_before)
    accepted_txs = [reward_tx]
    rejected_pending = []
    for pending_tx in state.get("pending", []):
        ok, _ = validate_transaction(pending_tx, working_utxo, None, True)
        if ok and pending_tx.get("type") not in ("genesis", "reward"):
            apply_tx_to_utxo(working_utxo, pending_tx)
            accepted_txs.append(pending_tx)
        else:
            rejected_pending.append(pending_tx)
    records = [canonical_json(tx) for tx in accepted_txs]
    header = {
        "index": next_index,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "previous_hash": previous_block["hash"],
        "merkle_root": merkle_root(records),
        "validator": chosen_addr,
    }
    block_hash = calculate_pos_block_hash(header)
    header["signature"] = sign(block_hash, private_key)
    block = {
        "header": header,
        "transactions": accepted_txs,
        "hash": block_hash,
    }
    blocks.append(block)
    state["pending"] = rejected_pending
    return block, "ok"
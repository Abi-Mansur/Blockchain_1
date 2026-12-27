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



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



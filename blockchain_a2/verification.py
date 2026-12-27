from blockchain.merkle import merkle_root
from crypto.signature import verify
from blockchain_a2.pos import calculate_pos_block_hash, choose_validator
from blockchain_a2.transactions import (
    FAUCET_AMOUNT,
    GENESIS_STAKE,
    REWARD_AMOUNT,
    apply_tx_to_utxo,
    canonical_json,
    validate_transaction,
)


def check_block_structure(blocks, index, block):
    header = block.get("header")
    if not isinstance(header, dict):
        return False, f"Block {index}: missing header"
    if header.get("index") != index:
        return False, f"Block {index}: wrong block number"
    expected_prev = "0" * 64 if index == 0 else blocks[index - 1].get("hash")
    if header.get("previous_hash") != expected_prev:
        return False, f"Block {index}: wrong previous hash"
    txs = block.get("transactions")
    if not isinstance(txs, list) or not txs:
        return False, f"Block {index}: invalid transactions list"
    try:
        records = [canonical_json(tx) for tx in txs]
        calc_root = merkle_root(records)
    except (TypeError, ValueError):
        return False, f"Block {index}: invalid transaction data"
    if calc_root != header.get("merkle_root"):
        return False, f"Block {index}: wrong Merkle root"
    calc_hash = calculate_pos_block_hash(header)
    if calc_hash != block.get("hash"):
        return False, f"Block {index}: wrong block hash"
    return True, calc_hash



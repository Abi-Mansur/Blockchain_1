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


def check_genesis_block(block, utxo_set):
    header = block["header"]
    if header.get("validator") is not None or header.get("signature") is not None:
        return False, "Block 0: genesis block must have no validator or signature"
    txs = block["transactions"]
    if len(txs) != 1:
        return False, "Block 0: genesis block must contain exactly one transaction"
    gtx = txs[0]
    if gtx.get("type") != "genesis":
        return False, "Block 0: genesis block transaction must have type genesis"
    ok, reason = validate_transaction(gtx, utxo_set, None, True)
    if not ok:
        return False, f"Block 0: {reason}"
    outputs = gtx["outputs"]
    if len(outputs) != 1 or outputs[0]["amount"] != GENESIS_STAKE or not outputs[0].get("locked", False):
        return False, "Block 0: genesis transaction must give 50 locked coins"
    apply_tx_to_utxo(utxo_set, gtx)
    return True, outputs[0]["address"]


def check_validator_and_signature(index, block, prev_hash, block_hash, utxo_set):
    header = block["header"]
    try:
        expected_validator = choose_validator(prev_hash, index, utxo_set)
    except ValueError as err:
        return False, f"Block {index}: {err}"
    actual_validator = header.get("validator")
    if actual_validator != expected_validator:
        return False, f"Block {index}: wrong validator"
    sig = header.get("signature")
    if not isinstance(sig, str) or not verify(block_hash, sig, expected_validator):
        return False, f"Block {index}: wrong validator signature"
    return True, expected_validator


def check_transaction(index, tx, utxo_set, starting_validator, block_validator, faucet_accounts):
    ok, reason = validate_transaction(tx, utxo_set, None, True)
    if not ok:
        return False, f"Block {index}: {reason}"
    tx_type = tx["type"]
    if tx_type == "genesis":
        return False, f"Block {index}: genesis transaction allowed only in block 0"
    if tx_type == "faucet":
        if len(tx["outputs"]) != 1 or tx["outputs"][0]["amount"] != FAUCET_AMOUNT:
            return False, f"Block {index}: faucet must give exactly 100 coins in one output"
        if tx["outputs"][0].get("locked", False):
            return False, f"Block {index}: faucet coins must not be locked"
        receiver = tx["outputs"][0]["address"]
        if receiver == starting_validator:
            return False, f"Block {index}: starting validator cannot receive faucet coins"
        if receiver in faucet_accounts:
            return False, f"Block {index}: duplicate faucet for account"
        faucet_accounts.add(receiver)
    if tx_type == "reward":
        if len(tx["outputs"]) != 1 or tx["outputs"][0]["amount"] != REWARD_AMOUNT:
            return False, f"Block {index}: reward must be exactly 10 coins in one output"
        if tx["outputs"][0].get("locked", False):
            return False, f"Block {index}: reward coins must not be locked"
        if tx["outputs"][0]["address"] != block_validator:
            return False, f"Block {index}: reward must go to the chosen validator"
    apply_tx_to_utxo(utxo_set, tx)
    return True, "ok"


def check_total_supply(index, utxo_set, faucet_accounts):
    actual_total = sum(utxo["amount"] for utxo in utxo_set.values())
    expected_total = GENESIS_STAKE + FAUCET_AMOUNT * len(faucet_accounts) + REWARD_AMOUNT * index
    if actual_total != expected_total:
        return False, f"Block {index}: wrong total coins ({actual_total} != {expected_total})"
    return True, actual_total


def verify_chain(blocks):
    if not blocks:
        return False, "Block 0: blockchain has no genesis block"
    utxo_set = {}
    faucet_accounts = set()
    starting_validator = None
    for index, block in enumerate(blocks):
        ok, info = check_block_structure(blocks, index, block)
        if not ok:
            return False, info
        block_hash = info
        if index == 0:
            ok, start_info = check_genesis_block(block, utxo_set)
            if not ok:
                return False, start_info
            starting_validator = start_info
            continue
        prev_hash = blocks[index - 1]["hash"]
        ok, val_info = check_validator_and_signature(index, block, prev_hash, block_hash, utxo_set)
        if not ok:
            return False, val_info
        block_validator = val_info
        reward_count = 0
        for tx in block["transactions"]:
            if tx.get("type") == "reward":
                reward_count += 1
            ok, tx_msg = check_transaction(index, tx, utxo_set, starting_validator, block_validator, faucet_accounts)
            if not ok:
                return False, tx_msg
        if reward_count != 1:
            return False, f"Block {index}: expected exactly one reward transaction of 10 coins"
        ok, supply_msg = check_total_supply(index, utxo_set, faucet_accounts)
        if not ok:
            return False, supply_msg
    total_coins = sum(utxo["amount"] for utxo in utxo_set.values())
    return True, f"Blockchain is valid (blocks: {len(blocks)}, accounts: {len(faucet_accounts)}, total coins: {total_coins})"
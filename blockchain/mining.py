from datetime import datetime, timezone

from blockchain.merkle import merkle_root

from blockchain.block import calculate_block_hash


DIFFICULTY_PREFIX = "00"

REWARD = 50


def mine_block(state, miner_name):

    previous = state["blocks"][-1]

    records = [
        f"reward -> {miner_name}: {REWARD}"
    ] + state["pending"][:]

    header = {

        "index": len(state["blocks"]),

        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "previous_hash": previous["hash"],

        "merkle_root": merkle_root(records),

        "miner": miner_name,

        "nonce": 0

    }

    while True:

        block_hash = calculate_block_hash(header)

        if block_hash.startswith(DIFFICULTY_PREFIX):

            break

        header["nonce"] += 1

    block = {

        "header": header,

        "records": records,

        "hash": block_hash

    }

    state["blocks"].append(block)

    state["pending"] = []

    return block
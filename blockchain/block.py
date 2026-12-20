import json

from datetime import datetime, timezone

from hash_function.sha256 import sha256


def header_text(header):

    return json.dumps(
        header,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False
    )


def calculate_block_hash(header):

    return sha256(header_text(header))


def create_genesis_block():

    from blockchain.merkle import merkle_root

    records = ["Genesis block"]

    header = {

        "index": 0,

        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),

        "previous_hash": "0" * 64,

        "merkle_root": merkle_root(records),

        "miner": "System",

        "nonce": 0
    }

    return {

        "header": header,

        "records": records,

        "hash": calculate_block_hash(header)

    }
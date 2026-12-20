from datetime import datetime, timezone

from blockchain.merkle import merkle_root

from blockchain.block import calculate_block_hash


DIFFICULTY_PREFIX = "00"

REWARD = 50



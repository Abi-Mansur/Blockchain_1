import json
from pathlib import Path
from blockchain_a2.pos import STARTING_VALIDATOR_NAME, create_genesis_block
from blockchain_a2.wallet import (
    DEFAULT_WALLET_FILE,
    create_account,
    get_account_by_name,
    load_wallet,
)

CHAIN_FILE = Path("chain_pos.json")



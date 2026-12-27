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


def load_state(chain_path=CHAIN_FILE, wallet_path=DEFAULT_WALLET_FILE, starting_name=STARTING_VALIDATOR_NAME):
    path = Path(chain_path)
    if not path.exists():
        wallet = load_wallet(wallet_path)
        starter = get_account_by_name(wallet, starting_name)
        if not starter:
            starter = create_account(starting_name, wallet_path)
        state = {
            "blocks": [create_genesis_block(starter["address"])],
            "pending": [],
        }
        save_state(state, path)
        return state
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as error:
        raise RuntimeError(f"Cannot read {path}: {error}")


def save_state(state, chain_path=CHAIN_FILE):
    path = Path(chain_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(
        json.dumps(state, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    temp.replace(path)
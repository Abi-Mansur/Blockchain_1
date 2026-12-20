import json

from pathlib import Path

from blockchain.block import create_genesis_block


CHAIN_FILE = Path("chain.json")


def load_state():

    if not CHAIN_FILE.exists():

        state = {

            "blocks": [create_genesis_block()],

            "pending": []

        }

        save_state(state)

        return state

    try:

        return json.loads(
            CHAIN_FILE.read_text(encoding="utf-8")
        )

    except (json.JSONDecodeError, OSError) as error:

        raise RuntimeError(
            f"Cannot read {CHAIN_FILE}: {error}"
        )


def save_state(state):

    temporary = CHAIN_FILE.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(
            state,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )

    temporary.replace(CHAIN_FILE)
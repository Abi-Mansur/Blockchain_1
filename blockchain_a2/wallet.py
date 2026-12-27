import json
from pathlib import Path
from crypto.rsa import generate_keys

DEFAULT_WALLET_FILE = Path("wallet.json")


def short_address(address):
    if not address:
        return "none"
    part = address.split(":", 1)[-1]
    if len(part) <= 10:
        return part
    return f"{part[:4]}...{part[-4:]}"


def load_wallet(wallet_path=DEFAULT_WALLET_FILE):
    path = Path(wallet_path)
    if not path.exists():
        wallet = {"accounts": {}}
        save_wallet(wallet, path)
        return wallet
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as error:
        raise RuntimeError(f"Cannot read {path}: {error}")



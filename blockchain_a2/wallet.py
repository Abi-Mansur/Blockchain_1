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


def save_wallet(wallet, wallet_path=DEFAULT_WALLET_FILE):
    path = Path(wallet_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(
        json.dumps(wallet, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    temp.replace(path)


def create_account(name, wallet_path=DEFAULT_WALLET_FILE, bits=512):
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Account name cannot be empty")
    wallet = load_wallet(wallet_path)
    if clean_name in wallet["accounts"]:
        raise ValueError(f"Account '{clean_name}' already exists")
    public_key, private_key = generate_keys(bits)
    account = {
        "name": clean_name,
        "address": public_key,
        "private_key": private_key,
    }
    wallet["accounts"][clean_name] = account
    save_wallet(wallet, wallet_path)
    return account


def get_account_by_name(wallet, name):
    return wallet.get("accounts", {}).get(name.strip())


def get_name_for_address(wallet, address):
    for name, data in wallet.get("accounts", {}).items():
        if data.get("address") == address:
            return name
    return None


def format_label(wallet, address):
    if not address:
        return "Genesis"
    name = get_name_for_address(wallet, address)
    short = short_address(address)
    if name:
        return f"{name} ({short})"
    return short


def resolve_address(wallet, identifier):
    clean_id = identifier.strip()
    acc = get_account_by_name(wallet, clean_id)
    if acc:
        return acc["address"]
    if ":" in clean_id:
        return clean_id
    return None


def get_private_key(wallet, address):
    for data in wallet.get("accounts", {}).values():
        if data.get("address") == address:
            return data.get("private_key")
    return None


def calculate_balance(utxo_set, address):
    available = 0
    locked = 0
    for utxo in utxo_set.values():
        if utxo["address"] == address:
            if utxo.get("locked", False):
                locked += utxo["amount"]
            else:
                available += utxo["amount"]
    return available, locked


def list_accounts_balances(wallet, utxo_set):
    rows = []
    seen = set()
    for name, data in wallet.get("accounts", {}).items():
        addr = data["address"]
        seen.add(addr)
        avail, locked = calculate_balance(utxo_set, addr)
        rows.append({
            "name": name,
            "address": addr,
            "available": avail,
            "locked": locked,
            "in_wallet": True,
        })
    extra_addrs = sorted({u["address"] for u in utxo_set.values()} - seen)
    for addr in extra_addrs:
        avail, locked = calculate_balance(utxo_set, addr)
        rows.append({
            "name": short_address(addr),
            "address": addr,
            "available": avail,
            "locked": locked,
            "in_wallet": False,
        })
    return rows
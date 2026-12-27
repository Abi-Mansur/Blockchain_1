import argparse
from pathlib import Path
from blockchain.merkle import merkle_proof, verify_merkle_proof
from crypto.signature import sign, verify
from blockchain_a2.pos import create_block
from blockchain_a2.storage import (
    CHAIN_FILE,
    load_state,
    save_state,
)
from blockchain_a2.transactions import (
    SAMPLE_NOTE,
    apply_tx_to_utxo,
    build_utxo_set,
    canonical_json,
    create_faucet_tx,
    create_stake_tx,
    create_transfer_tx,
    create_unstake_tx,
)
from blockchain_a2.verification import verify_chain
from blockchain_a2.wallet import (
    DEFAULT_WALLET_FILE,
    calculate_balance,
    create_account,
    format_label,
    get_name_for_address,
    get_private_key,
    list_accounts_balances,
    load_wallet,
    resolve_address,
    short_address,
)


def show_menu(chain_path, wallet_path, state):
    print("\n========== POS BLOCKCHAIN (ASSIGNMENT 2) ==========")
    print(f"Chain: {chain_path} | Wallet: {wallet_path} | Blocks: {len(state['blocks'])} | Waiting: {len(state['pending'])}")
    print("1. Create an account (+100 faucet)")
    print("2. Show accounts and balances")
    print("3. Show account transaction history")
    print("4. Send coins (transfer)")
    print("5. Stake coins")
    print("6. Unstake coins")
    print("7. Show waiting transactions")
    print("8. Create block")
    print("9. Verify")
    print("10. Show block details (explorer)")
    print("11. Search transaction by ID")
    print("12. Check a transaction with a Merkle proof")
    print("13. Demo digital signature (3 cases)")
    print("0. Exit")


def show_accounts(wallet, utxo_set):
    rows = list_accounts_balances(wallet, utxo_set)
    print("\nAccounts:")
    if not rows:
        print("  (none)")
    for row in rows:
        tag = "" if row["in_wallet"] else " [no key in wallet]"
        short_addr = short_address(row["address"])
        print(f"  {row['name']} ({short_addr}) | Available: {row['available']} | Locked: {row['locked']}{tag}")


def show_account_history(blocks, pending, wallet, target_addr):
    utxo_replay = {}
    avail, locked = calculate_balance(build_utxo_set(blocks), target_addr)
    label = format_label(wallet, target_addr)
    print(f"\nAccount: {label}    Available: {avail}    Locked: {locked}\n")
    print(f"{'Block':<7} {'Type':<10} {'From / To':<26} {'Amount':>14}")
    found_any = False
    for block in blocks:
        block_idx = block["header"]["index"]
        for tx in block.get("transactions", []):
            tx_type = tx["type"]
            spent = 0
            senders = []
            for inp in tx.get("inputs", []):
                ref = (inp["tx_id"], inp["output_index"])
                prev_out = utxo_replay.get(ref)
                if prev_out:
                    senders.append(prev_out["address"])
                    if prev_out["address"] == target_addr:
                        spent += prev_out["amount"]
            recv_unlocked = sum(o["amount"] for o in tx["outputs"] if o["address"] == target_addr and not o.get("locked", False))
            recv_locked = sum(o["amount"] for o in tx["outputs"] if o["address"] == target_addr and o.get("locked", False))
            involved = (spent > 0) or (recv_unlocked > 0) or (recv_locked > 0)
            if involved:
                found_any = True
                if tx_type == "genesis":
                    print(f"{block_idx:<7} {'genesis':<10} {'-':<26} {'+' + str(recv_locked) + ' (lock)':>14}")
                elif tx_type == "faucet":
                    print(f"{block_idx:<7} {'faucet':<10} {'-':<26} {'+' + str(recv_unlocked):>14}")
                elif tx_type == "reward":
                    print(f"{block_idx:<7} {'reward':<10} {'block reward':<26} {'+' + str(recv_unlocked):>14}")
                elif tx_type == "stake":
                    print(f"{block_idx:<7} {'stake':<10} {'self (locked)':<26} {str(recv_locked) + ' lock':>14}")
                elif tx_type == "unstake":
                    print(f"{block_idx:<7} {'unstake':<10} {'self (unlocked)':<26} {'+' + str(recv_unlocked) + ' avail':>14}")
                elif tx_type == "transfer":
                    net = recv_unlocked + recv_locked - spent
                    if net < 0:
                        others = [o["address"] for o in tx["outputs"] if o["address"] != target_addr]
                        to_name = get_name_for_address(wallet, others[0]) or short_address(others[0]) if others else "self"
                        print(f"{block_idx:<7} {'transfer':<10} {'to ' + to_name:<26} {str(net):>14}")
                    elif net > 0:
                        from_name = get_name_for_address(wallet, senders[0]) or short_address(senders[0]) if senders else "?"
                        print(f"{block_idx:<7} {'transfer':<10} {'from ' + from_name:<26} {'+' + str(net):>14}")
                    else:
                        print(f"{block_idx:<7} {'transfer':<10} {'to self':<26} {'0':>14}")
            apply_tx_to_utxo(utxo_replay, tx)
    for tx in pending:
        if any(o["address"] == target_addr for o in tx.get("outputs", [])):
            found_any = True
            amt = sum(o["amount"] for o in tx["outputs"] if o["address"] == target_addr)
            print(f"{'wait':<7} {tx['type']:<10} {'(waiting)':<26} {'+' + str(amt):>14}")
    if not found_any:
        print("  (no transactions for this account yet)")


def show_tx_summary(tx, wallet):
    short_id = tx["id"][:12] + "..."
    outs = ", ".join(
        f"{format_label(wallet, o['address'])}:{o['amount']}{'[L]' if o.get('locked') else ''}"
        for o in tx.get("outputs", [])
    )
    print(f"  - [{tx['type']}] id={short_id} note='{tx.get('note', '')}' -> {outs}")


def show_block(block, wallet):
    h = block["header"]
    print(f"\nBlock #{h['index']}")
    print("  Time:          ", h["timestamp"])
    print("  Block hash:    ", block["hash"])
    print("  Previous hash: ", h["previous_hash"])
    print("  Merkle root:   ", h["merkle_root"])
    print("  Validator:     ", format_label(wallet, h["validator"]))
    sig = h.get("signature")
    print("  Signature:     ", (sig[:20] + "..." + sig[-12:]) if sig else "None (Genesis)")
    print(f"  Transactions ({len(block.get('transactions', []))}):")
    for tx in block.get("transactions", []):
        show_tx_summary(tx, wallet)


def show_transaction_detail(tx, block_number, status, wallet):
    print(f"\nTransaction ID: {tx['id']}")
    print(f"  Status:       {status}")
    print(f"  Block number: {block_number if block_number is not None else '-'}")
    print(f"  Type:         {tx['type']}")
    print(f"  Note:         {tx.get('note', '')}")
    print(f"  Timestamp:    {tx.get('timestamp', '')}")
    print("  Inputs:")
    if not tx.get("inputs"):
        print("    (none)")
    for inp in tx.get("inputs", []):
        sig = inp.get("signature", "")
        print(f"    - {inp['tx_id'][:12]}...[{inp['output_index']}] sig={sig[:16]}...")
    print("  Outputs:")
    for idx, out in enumerate(tx.get("outputs", [])):
        lock_txt = " (LOCKED)" if out.get("locked") else ""
        print(f"    - [{idx}] {format_label(wallet, out['address'])}: {out['amount']}{lock_txt}")


def show_pending(pending, wallet):
    print("\nWaiting transactions:")
    if not pending:
        print("  No waiting transactions.")
    for idx, tx in enumerate(pending, 1):
        print(f"{idx}.")
        show_tx_summary(tx, wallet)


def show_signature_demo(wallet):
    print("\nDigital Signature Demo (3 cases):")
    accounts = list(wallet.get("accounts", {}).values())
    if len(accounts) < 2:
        print("  Create at least 2 accounts first to test wrong public key.")
        return
    alice = accounts[0]
    bob = accounts[1]
    message = "Alice pays Bob 30 coins"
    signature = sign(message, alice["private_key"])
    case1 = verify(message, signature, alice["address"])
    case2 = verify("Alice pays Bob 300 coins", signature, alice["address"])
    case3 = verify(message, signature, bob["address"])
    print(f"  1. Valid signature:       {case1}")
    print(f"  2. Changed message:       {case2}")
    print(f"  3. Wrong public key:      {case3}")


def find_tx_by_id(state, query_id):
    clean = query_id.strip().lower()
    if not clean:
        return None, None, None
    for block in state["blocks"]:
        b_idx = block["header"]["index"]
        for tx in block.get("transactions", []):
            if tx["id"].lower() == clean or tx["id"].lower().startswith(clean):
                return tx, b_idx, "confirmed"
    for tx in state.get("pending", []):
        if tx["id"].lower() == clean or tx["id"].lower().startswith(clean):
            return tx, None, "waiting"
    return None, None, None


def main():
    parser = argparse.ArgumentParser(description="Assignment 2 PoS Blockchain Console Client")
    parser.add_argument("--chain", default=str(CHAIN_FILE), help="Path to blockchain JSON file")
    parser.add_argument("--wallet", default=str(DEFAULT_WALLET_FILE), help="Path to wallet JSON file")
    args = parser.parse_args()
    chain_path = Path(args.chain)
    wallet_path = Path(args.wallet)

    while True:
        state = load_state(chain_path, wallet_path)
        wallet = load_wallet(wallet_path)
        show_menu(chain_path, wallet_path, state)
        choice = input("Choose option: ").strip()

        if choice == "1":
            name = input("Enter new account name (e.g. Alice): ").strip()
            try:
                acc = create_account(name, wallet_path)
                faucet_tx = create_faucet_tx(acc["address"])
                state = load_state(chain_path, wallet_path)
                state["pending"].append(faucet_tx)
                save_state(state, chain_path)
                print(f"Created account {acc['name']} ({short_address(acc['address'])}). Faucet (+100) added to waiting list.")
            except ValueError as err:
                print(f"Error: {err}")

        elif choice == "2":
            utxo_set = build_utxo_set(state["blocks"])
            show_accounts(wallet, utxo_set)

        elif choice == "3":
            ident = input("Account name or full address: ").strip()
            addr = resolve_address(wallet, ident)
            if not addr:
                print("Account not found.")
            else:
                show_account_history(state["blocks"], state["pending"], wallet, addr)

        elif choice == "4":
            sender_id = input("Sender account name: ").strip()
            receiver_id = input("Receiver account name or address: ").strip()
            raw_amount = input("Amount (whole number): ").strip()
            note = input(f"Note (default '{SAMPLE_NOTE}'): ").strip() or SAMPLE_NOTE
            sender_addr = resolve_address(wallet, sender_id)
            receiver_addr = resolve_address(wallet, receiver_id)
            sender_priv = get_private_key(wallet, sender_addr) if sender_addr else None
            if not sender_priv:
                print("Rejected: sender private key not found in this wallet.")
            elif not receiver_addr:
                print("Rejected: receiver address not found.")
            else:
                try:
                    amount = int(raw_amount)
                except ValueError:
                    print("Rejected: an amount is zero, negative or not a whole number")
                    continue
                utxo_set = build_utxo_set(state["blocks"])
                tx, msg = create_transfer_tx(utxo_set, state["pending"], sender_addr, sender_priv, receiver_addr, amount, note)
                if tx:
                    state["pending"].append(tx)
                    save_state(state, chain_path)
                    print(f"Transfer added to waiting list. tx_id: {tx['id']}")
                else:
                    print(msg)

        elif choice == "5":
            owner_id = input("Account name to stake from: ").strip()
            raw_amount = input("Amount to stake: ").strip()
            owner_addr = resolve_address(wallet, owner_id)
            owner_priv = get_private_key(wallet, owner_addr) if owner_addr else None
            if not owner_priv:
                print("Rejected: private key not found in this wallet.")
            else:
                try:
                    amount = int(raw_amount)
                except ValueError:
                    print("Rejected: an amount is zero, negative or not a whole number")
                    continue
                utxo_set = build_utxo_set(state["blocks"])
                tx, msg = create_stake_tx(utxo_set, state["pending"], owner_addr, owner_priv, amount)
                if tx:
                    state["pending"].append(tx)
                    save_state(state, chain_path)
                    print(f"Stake added to waiting list. tx_id: {tx['id']}")
                else:
                    print(msg)

        elif choice == "6":
            owner_id = input("Account name to unstake from: ").strip()
            raw_amount = input("Amount to unstake: ").strip()
            owner_addr = resolve_address(wallet, owner_id)
            owner_priv = get_private_key(wallet, owner_addr) if owner_addr else None
            if not owner_priv:
                print("Rejected: private key not found in this wallet.")
            else:
                try:
                    amount = int(raw_amount)
                except ValueError:
                    print("Rejected: an amount is zero, negative or not a whole number")
                    continue
                utxo_set = build_utxo_set(state["blocks"])
                tx, msg = create_unstake_tx(utxo_set, state["pending"], owner_addr, owner_priv, amount)
                if tx:
                    state["pending"].append(tx)
                    save_state(state, chain_path)
                    print(f"Unstake added to waiting list. tx_id: {tx['id']}")
                else:
                    print(msg)

        elif choice == "7":
            show_pending(state["pending"], wallet)

        elif choice == "8":
            block, msg = create_block(state, wallet)
            if block:
                save_state(state, chain_path)
                print(f"Block #{block['header']['index']} created by {format_label(wallet, block['header']['validator'])}!")
                print("Hash:", block["hash"])
                print("Transactions:", len(block["transactions"]))
            else:
                print(msg)

        elif choice == "9":
            valid, message = verify_chain(state["blocks"])
            print(message)

        elif choice == "10":
            raw_idx = input(f"Block number (0..{len(state['blocks']) - 1}): ").strip()
            try:
                idx = int(raw_idx)
                if idx < 0 or idx >= len(state["blocks"]):
                    raise IndexError
                show_block(state["blocks"][idx], wallet)
            except (ValueError, IndexError):
                print("Invalid block number.")

        elif choice == "11":
            tx_query = input("Enter full transaction ID (or unique prefix): ").strip()
            tx, b_idx, status = find_tx_by_id(state, tx_query)
            if tx:
                show_transaction_detail(tx, b_idx, status, wallet)
            else:
                print("Transaction not found.")

        elif choice == "12":
            try:
                b_idx = int(input(f"Block number (0..{len(state['blocks']) - 1}): ").strip())
                block = state["blocks"][b_idx]
                records = [canonical_json(t) for t in block["transactions"]]
                for i, t in enumerate(block["transactions"], 1):
                    print(f"  {i}. [{t['type']}] {t['id'][:16]}...")
                tx_idx = int(input("Transaction index (starting from 1): ").strip()) - 1
                proof = merkle_proof(records, tx_idx)
                ok = verify_merkle_proof(records[tx_idx], proof, block["header"]["merkle_root"])
                print("Merkle proof:", proof)
                print("Merkle proof valid:", ok)
            except (ValueError, IndexError):
                print("Invalid block or transaction index.")

        elif choice == "13":
            show_signature_demo(wallet)

        elif choice == "0":
            print("Goodbye.")
            break

        else:
            print("Unknown option.")


if __name__ == "__main__":
    main()
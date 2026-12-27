import copy
import json
from pathlib import Path
from blockchain.merkle import merkle_root
from crypto.rsa import decrypt, encrypt, generate_keys
from crypto.signature import sign, verify
from blockchain_a2.pos import (
    STARTING_VALIDATOR_NAME,
    calculate_pos_block_hash,
    create_block,
    get_stakes,
)
from blockchain_a2.storage import load_state, save_state
from blockchain_a2.transactions import (
    SAMPLE_NOTE,
    build_utxo_set,
    calculate_tx_id,
    canonical_json,
    create_faucet_tx,
    create_stake_tx,
    create_transfer_tx,
    sign_tx_inputs,
)
from blockchain_a2.verification import verify_chain
from blockchain_a2.wallet import (
    calculate_balance,
    create_account,
    get_name_for_address,
    get_private_key,
    load_wallet,
)

DEMO_DIR = Path("demo_data")
ATTACK_DIR = DEMO_DIR / "attacks"


def reset_file(path):
    if path.exists():
        path.unlink()


def recompute_and_resign_block(block, wallet):
    records = [canonical_json(tx) for tx in block["transactions"]]
    block["header"]["merkle_root"] = merkle_root(records)
    block_hash = calculate_pos_block_hash(block["header"])
    val_addr = block["header"]["validator"]
    val_priv = get_private_key(wallet, val_addr)
    block["header"]["signature"] = sign(block_hash, val_priv)
    block["hash"] = block_hash


def run_task1_and_task2_demo():
    print("=== TASK 1: RSA ===")
    pub_small = (17, 3233)
    priv_small = (2753, 3233)
    enc_small = encrypt(65, pub_small)
    dec_small = decrypt(enc_small, priv_small)
    print(f"Textbook RSA: 65 -> {enc_small} -> {dec_small}")
    pub_a, priv_a = generate_keys(512)
    pub_b, priv_b = generate_keys(512)
    long_msg = "Blockchain Assignment 2 RSA chunk test! " * 4
    cipher_blocks = encrypt(long_msg, pub_a)
    ok_dec = decrypt(cipher_blocks, priv_a)
    bad_dec = decrypt(cipher_blocks, priv_b)
    print(f"512-bit modulus bits: {int(pub_a.split(':')[1], 16).bit_length()}")
    print(f"Correct key matches: {ok_dec == long_msg} | Wrong key matches: {bad_dec == long_msg}")

    print("\n=== TASK 2: DIGITAL SIGNATURE (3 CASES) ===")
    msg = "Alice sends 30 coins to Bob"
    sig = sign(msg, priv_a)
    print("1. Valid signature:  ", verify(msg, sig, pub_a))
    print("2. Changed message:  ", verify("Alice sends 300 coins to Bob", sig, pub_a))
    print("3. Wrong public key: ", verify(msg, sig, pub_b))


def run_demo_scenario_and_attacks():
    print("\n=== DEMONSTRATION SCENARIO (STEPS 1-7) ===")
    chain_path = DEMO_DIR / "chain_demo.json"
    wallet_path = DEMO_DIR / "wallet_demo.json"
    reset_file(chain_path)
    reset_file(wallet_path)

    state = load_state(chain_path, wallet_path, STARTING_VALIDATOR_NAME)
    wallet = load_wallet(wallet_path)
    victor = wallet["accounts"][STARTING_VALIDATOR_NAME]
    print(f"Step 1: Genesis created with {STARTING_VALIDATOR_NAME} (50 locked).")

    alice = create_account("Alice", wallet_path)
    bob = create_account("Bob", wallet_path)
    wallet = load_wallet(wallet_path)
    state["pending"].append(create_faucet_tx(alice["address"]))
    state["pending"].append(create_faucet_tx(bob["address"]))
    blk1, msg1 = create_block(state, wallet)
    assert blk1 is not None, msg1
    save_state(state, chain_path)
    utxo = build_utxo_set(state["blocks"])
    print("Step 2 balances ->",
          "Alice:", calculate_balance(utxo, alice["address"]),
          "Bob:", calculate_balance(utxo, bob["address"]),
          "Victor:", calculate_balance(utxo, victor["address"]))

    tx30, msg = create_transfer_tx(utxo, state["pending"], alice["address"], alice["private_key"], bob["address"], 30, SAMPLE_NOTE)
    assert tx30 is not None, msg
    state["pending"].append(tx30)
    blk2, msg2 = create_block(state, wallet)
    assert blk2 is not None, msg2
    save_state(state, chain_path)
    utxo = build_utxo_set(state["blocks"])
    print("Step 3 balances ->",
          "Alice:", calculate_balance(utxo, alice["address"]),
          "Bob:", calculate_balance(utxo, bob["address"]),
          "Victor:", calculate_balance(utxo, victor["address"]))

    bad_500, reason_500 = create_transfer_tx(utxo, state["pending"], alice["address"], alice["private_key"], bob["address"], 500, SAMPLE_NOTE)
    print("Step 4 (Alice sends 500):", bad_500 is None, "|", reason_500)

    stake_tx, smsg = create_stake_tx(utxo, state["pending"], bob["address"], bob["private_key"], 50, SAMPLE_NOTE)
    assert stake_tx is not None, smsg
    state["pending"].append(stake_tx)
    blk3, msg3 = create_block(state, wallet)
    assert blk3 is not None, msg3
    save_state(state, chain_path)
    utxo = build_utxo_set(state["blocks"])
    bad_130, reason_130 = create_transfer_tx(utxo, state["pending"], bob["address"], bob["private_key"], alice["address"], 130, SAMPLE_NOTE)
    print("Step 5 (Bob stakes 50, tries to send 130):", bad_130 is None, "|", reason_130)

    picked_counts = {}
    for _ in range(20):
        blk, msg = create_block(state, wallet)
        assert blk is not None, msg
        vname = get_name_for_address(wallet, blk["header"]["validator"])
        picked_counts[vname] = picked_counts.get(vname, 0) + 1
    save_state(state, chain_path)
    print("Step 6 (validators chosen across 20 blocks):", picked_counts)

    valid, vmsg = verify_chain(state["blocks"])
    print("Step 7 (clean verify):", valid, "|", vmsg)

    ATTACK_DIR.mkdir(parents=True, exist_ok=True)

    
    atk1 = copy.deepcopy(state)
    atk1_tx = atk1["blocks"][2]["transactions"][1]
    atk1_tx["outputs"][0]["amount"] = 300
    atk1_tx["id"] = calculate_tx_id(atk1_tx)
    recompute_and_resign_block(atk1["blocks"][2], wallet)
    save_state(atk1, ATTACK_DIR / "attack_changed_amount.json")

    
    atk2 = copy.deepcopy(state)
    alice_faucet_id = atk2["blocks"][1]["transactions"][1]["id"]
    ds_tx = {
        "type": "transfer",
        "inputs": [{"tx_id": alice_faucet_id, "output_index": 0, "signature": ""}],
        "outputs": [{"address": bob["address"], "amount": 100, "locked": False}],
        "note": SAMPLE_NOTE,
        "timestamp": atk2["blocks"][3]["header"]["timestamp"],
    }
    sign_tx_inputs(ds_tx, alice["private_key"])
    atk2["blocks"][3]["transactions"].append(ds_tx)
    recompute_and_resign_block(atk2["blocks"][3], wallet)
    save_state(atk2, ATTACK_DIR / "attack_double_spend.json")

    
    atk3 = copy.deepcopy(state)
    atk3_sig = atk3["blocks"][2]["transactions"][1]["inputs"][0]["signature"]
    flipped = ("0" if atk3_sig[0] != "0" else "1") + atk3_sig[1:]
    atk3["blocks"][2]["transactions"][1]["inputs"][0]["signature"] = flipped
    recompute_and_resign_block(atk3["blocks"][2], wallet)
    save_state(atk3, ATTACK_DIR / "attack_forged_signature.json")

    
    atk4 = copy.deepcopy(state)
    real_val = atk4["blocks"][4]["header"]["validator"]
    wrong_val = bob["address"] if real_val == victor["address"] else victor["address"]
    atk4["blocks"][4]["header"]["validator"] = wrong_val
    atk4["blocks"][4]["transactions"][0]["outputs"][0]["address"] = wrong_val
    atk4["blocks"][4]["transactions"][0]["id"] = calculate_tx_id(atk4["blocks"][4]["transactions"][0])
    recompute_and_resign_block(atk4["blocks"][4], wallet)
    save_state(atk4, ATTACK_DIR / "attack_wrong_validator.json")

    print("\n=== TASK 6: 4 ATTACKS ===")
    for label, fname in (
        ("Changed amount", "attack_changed_amount.json"),
        ("Double spend", "attack_double_spend.json"),
        ("Forged signature", "attack_forged_signature.json"),
        ("Wrong validator", "attack_wrong_validator.json"),
    ):
        data = json.loads((ATTACK_DIR / fname).read_text(encoding="utf-8"))
        ok, msg = verify_chain(data["blocks"])
        print(f"  {label:<18} -> valid={ok} | {msg}")


def run_pos_experiment(num_blocks=100):
    print(f"\n=== TASK 5: POS EXPERIMENT ({num_blocks} BLOCKS, STAKES 50 / 30 / 20) ===")
    chain_path = DEMO_DIR / "experiment_chain.json"
    wallet_path = DEMO_DIR / "experiment_wallet.json"
    reset_file(chain_path)
    reset_file(wallet_path)

    state = load_state(chain_path, wallet_path, STARTING_VALIDATOR_NAME)
    alice = create_account("Alice", wallet_path)
    bob = create_account("Bob", wallet_path)
    wallet = load_wallet(wallet_path)

    state["pending"].append(create_faucet_tx(alice["address"]))
    state["pending"].append(create_faucet_tx(bob["address"]))
    create_block(state, wallet)

    utxo = build_utxo_set(state["blocks"])
    st_a, _ = create_stake_tx(utxo, state["pending"], alice["address"], alice["private_key"], 30, SAMPLE_NOTE)
    state["pending"].append(st_a)
    st_b, _ = create_stake_tx(utxo, state["pending"], bob["address"], bob["private_key"], 20, SAMPLE_NOTE)
    state["pending"].append(st_b)
    create_block(state, wallet)

    stakes = get_stakes(build_utxo_set(state["blocks"]))
    total_stake = sum(stakes.values())
    counts = {addr: 0 for addr in stakes}
    for _ in range(num_blocks):
        blk, msg = create_block(state, wallet)
        assert blk is not None, msg
        counts[blk["header"]["validator"]] += 1
    save_state(state, chain_path)

    print(f"{'Validator':<20} {'Stake':>7} {'Stake %':>9} {'Blocks':>8} {'Block %':>9}")
    for addr, stake in sorted(stakes.items(), key=lambda x: -x[1]):
        name = get_name_for_address(wallet, addr)
        s_pct = stake * 100 / total_stake
        b_pct = counts[addr] * 100 / num_blocks
        print(f"{name:<20} {stake:>7} {s_pct:>8.1f}% {counts[addr]:>8} {b_pct:>8.1f}%")
    ok, vmsg = verify_chain(state["blocks"])
    print("Experiment chain verify:", ok, "|", vmsg)


if __name__ == "__main__":
    run_task1_and_task2_demo()
    run_demo_scenario_and_attacks()
    run_pos_experiment(100)
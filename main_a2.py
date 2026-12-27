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



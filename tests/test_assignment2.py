import copy
import unittest
from crypto.rsa import decrypt, encrypt, generate_keys
from crypto.signature import sign, verify
from blockchain_a2.pos import create_block, create_genesis_block
from blockchain_a2.transactions import (
    SAMPLE_NOTE,
    build_utxo_set,
    calculate_tx_id,
    create_faucet_tx,
    create_stake_tx,
    create_transfer_tx,
    create_unstake_tx,
    sign_tx_inputs,
    validate_transaction,
)
from blockchain_a2.verification import verify_chain


class Assignment2Tests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.v_pub, cls.v_priv = generate_keys(512)
        cls.a_pub, cls.a_priv = generate_keys(512)
        cls.b_pub, cls.b_priv = generate_keys(512)
        cls.wallet = {
            "accounts": {
                "Victor": {"name": "Victor", "address": cls.v_pub, "private_key": cls.v_priv},
                "Alice": {"name": "Alice", "address": cls.a_pub, "private_key": cls.a_priv},
                "Bob": {"name": "Bob", "address": cls.b_pub, "private_key": cls.b_priv},
            }
        }

    def _fresh_state(self):
        state = {
            "blocks": [create_genesis_block(self.v_pub)],
            "pending": [create_faucet_tx(self.a_pub), create_faucet_tx(self.b_pub)],
        }
        create_block(state, self.wallet)
        return state

    def test_rsa_textbook_example(self):
        self.assertEqual(encrypt(65, (17, 3233)), 2790)
        self.assertEqual(decrypt(2790, (2753, 3233)), 65)

    def test_rsa_512_roundtrip_and_uniqueness(self):
        pub1, priv1 = generate_keys(512)
        pub2, priv2 = generate_keys(512)
        self.assertNotEqual(pub1, pub2)
        self.assertGreaterEqual(int(pub1.split(":")[1], 16).bit_length(), 512)
        text = "hello, blockchain! \x00 Leading and long text " * 4
        ct = encrypt(text, pub1)
        self.assertEqual(decrypt(ct, priv1), text)
        self.assertNotEqual(decrypt(ct, priv2), text)

    def test_digital_signature_three_cases(self):
        msg = "transfer 30"
        sig = sign(msg, self.a_priv)
        self.assertTrue(verify(msg, sig, self.a_pub))
        self.assertFalse(verify("transfer 31", sig, self.a_pub))
        self.assertFalse(verify(msg, sig, self.b_pub))

    def test_all_eight_rejection_rules(self):
        state = self._fresh_state()
        utxo = build_utxo_set(state["blocks"])
        alice_faucet_id = state["blocks"][1]["transactions"][1]["id"]
        bob_faucet_id = state["blocks"][1]["transactions"][2]["id"]

       
        tx_r1 = {"type": "transfer", "inputs": [{"tx_id": "0" * 64, "output_index": 0, "signature": ""}], "outputs": [{"address": self.b_pub, "amount": 10, "locked": False}], "note": SAMPLE_NOTE, "timestamp": "t"}
        sign_tx_inputs(tx_r1, self.a_priv)
        self.assertFalse(validate_transaction(tx_r1, utxo)[0])

       
        tx_r2a = {"type": "transfer", "inputs": [{"tx_id": alice_faucet_id, "output_index": 0, "signature": ""}, {"tx_id": alice_faucet_id, "output_index": 0, "signature": ""}], "outputs": [{"address": self.b_pub, "amount": 200, "locked": False}], "note": SAMPLE_NOTE, "timestamp": "t"}
        sign_tx_inputs(tx_r2a, self.a_priv)
        self.assertFalse(validate_transaction(tx_r2a, utxo)[0])

        
        tx_ok, _ = create_transfer_tx(utxo, [], self.a_pub, self.a_priv, self.b_pub, 30)
        self.assertFalse(validate_transaction(copy.deepcopy(tx_ok), utxo, [tx_ok])[0])

        
        tx_r3 = {"type": "transfer", "inputs": [{"tx_id": bob_faucet_id, "output_index": 0, "signature": ""}], "outputs": [{"address": self.a_pub, "amount": 100, "locked": False}], "note": SAMPLE_NOTE, "timestamp": "t"}
        sign_tx_inputs(tx_r3, self.a_priv)
        self.assertFalse(validate_transaction(tx_r3, utxo, None, False, self.a_pub)[0])

         
        tx_r4 = copy.deepcopy(tx_ok)
        tx_r4["inputs"][0]["signature"] = "ff"
        self.assertFalse(validate_transaction(tx_r4, utxo)[0])

       
        for bad_amt in (0, -5, 1.5, True):
            tx_r5 = {"type": "transfer", "inputs": [{"tx_id": alice_faucet_id, "output_index": 0, "signature": ""}], "outputs": [{"address": self.b_pub, "amount": bad_amt, "locked": False}], "note": SAMPLE_NOTE, "timestamp": "t"}
            sign_tx_inputs(tx_r5, self.a_priv)
            self.assertFalse(validate_transaction(tx_r5, utxo)[0])

        
        tx_r6 = {"type": "transfer", "inputs": [{"tx_id": alice_faucet_id, "output_index": 0, "signature": ""}], "outputs": [{"address": self.b_pub, "amount": 90, "locked": False}], "note": SAMPLE_NOTE, "timestamp": "t"}
        sign_tx_inputs(tx_r6, self.a_priv)
        self.assertFalse(validate_transaction(tx_r6, utxo)[0])

        
        gen_id = state["blocks"][0]["transactions"][0]["id"]
        tx_r7 = {"type": "transfer", "inputs": [{"tx_id": gen_id, "output_index": 0, "signature": ""}], "outputs": [{"address": self.a_pub, "amount": 50, "locked": False}], "note": SAMPLE_NOTE, "timestamp": "t"}
        sign_tx_inputs(tx_r7, self.v_priv)
        self.assertFalse(validate_transaction(tx_r7, utxo)[0])

        
        tx_r8, reason_r8 = create_unstake_tx(utxo, [], self.v_pub, self.v_priv, 50)
        self.assertIsNone(tx_r8)
        self.assertIn("no locked coins", reason_r8)

    def test_verify_valid_and_missing_key_guard(self):
        state = self._fresh_state()
        utxo = build_utxo_set(state["blocks"])
        st, _ = create_stake_tx(utxo, [], self.b_pub, self.b_priv, 50)
        state["pending"].append(st)
        create_block(state, self.wallet)
        ok, msg = verify_chain(state["blocks"])
        self.assertTrue(ok, msg)
        empty_wallet = {"accounts": {}}
        blk, msg_no_key = create_block(state, empty_wallet)
        self.assertIsNone(blk)
        self.assertIn("does not have the private key", msg_no_key)


if __name__ == "__main__":
    unittest.main()
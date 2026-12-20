import unittest

from hash_function.sha256 import sha256

from blockchain.merkle import (
    merkle_root,
    merkle_proof,
    verify_merkle_proof
)

from blockchain.mining import mine_block

from blockchain.verification import verify_chain

from blockchain.block import create_genesis_block


class BlockchainTests(unittest.TestCase):

    
    def test_sha256(self):

        self.assertEqual(
            sha256("abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        )


    def test_merkle_tree(self):

        records = ["Alice", "Bob", "Charlie"]

        root = merkle_root(records)

        self.assertEqual(len(root), 64)

    
    def test_merkle_proof(self):

        records = ["a", "b", "c"]

        proof = merkle_proof(records, 1)

        result = verify_merkle_proof(
            "b",
            proof,
            merkle_root(records)
        )

        self.assertTrue(result)

    
    def test_mining(self):

        state = {

            "blocks": [create_genesis_block()],

            "pending": ["Alice -> Bob: 10"]

        }

        mine_block(state, "MinerTest")

        valid, message = verify_chain(state["blocks"])

        self.assertTrue(valid)


if __name__ == "__main__":

    unittest.main()
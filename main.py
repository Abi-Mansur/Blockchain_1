from blockchain.storage import load_state, save_state

from blockchain.mining import mine_block

from blockchain.verification import verify_chain

from blockchain.merkle import (
    merkle_proof,
    verify_merkle_proof
)


def show_blocks(blocks):

    for block in blocks:

        h = block["header"]

        print(f"\nBlock #{h['index']} | Miner: {h['miner']}")

        print("Timestamp:", h["timestamp"])

        print("Previous hash:", h["previous_hash"])

        print("Merkle root:", h["merkle_root"])

        print("Nonce:", h["nonce"])

        print("Block hash:", block["hash"])

        print("Records:")

        for record in block["records"]:

            print(" -", record)


def main():

    miner = input("Enter miner name: ").strip() or "Miner1"

    while True:

        state = load_state()

        print("\n========== MY BLOCKCHAIN ==========")

        print(f"Miner: {miner} | File: chain.json | Blocks: {len(state['blocks'])}")

        print("1. Add a record")

        print("2. Show waiting records")

        print("3. Mine")

        print("4. Verify")

        print("5. Show blocks")

        print("6. Check a record with a Merkle proof")

        print("0. Exit")

        choice = input("Choose option: ").strip()

        
        if choice == "1":

            record = input(
                "Enter record (example Alice -> Bob: 10): "
            ).strip()

            if record:

                state["pending"].append(record)

                save_state(state)

                print("Record added.")

            else:

                print("Record cannot be empty.")

        
        elif choice == "2":

            if not state["pending"]:

                print("No waiting records.")

            else:

                for number, record in enumerate(state["pending"], 1):

                    print(f"{number}. {record}")

        
        elif choice == "3":

            block = mine_block(state, miner)

            save_state(state)

            h = block["header"]

            print("\nBlock mined successfully!")

            print("Block number:", h["index"])

            print("Number of records:", len(block["records"]))

            print("Merkle root:", h["merkle_root"])

            print("Nonce:", h["nonce"])

            print("Block hash:", block["hash"])

        
        elif choice == "4":

            valid, message = verify_chain(state["blocks"])

            print(message)

    
        elif choice == "5":

            show_blocks(state["blocks"])

        
        elif choice == "6":

            if len(state["blocks"]) < 2:

                print("Mine a block with records first.")

                continue

            show_blocks(state["blocks"])

            try:

                block_index = int(input("Block number: "))

                record_index = int(
                    input("Record index (starting from 1): ")
                ) - 1

                block = state["blocks"][block_index]

                record = block["records"][record_index]

                proof = merkle_proof(
                    block["records"],
                    record_index
                )

                valid = verify_merkle_proof(
                    record,
                    proof,
                    block["header"]["merkle_root"]
                )

                print("Record:", record)

                print("Proof:", proof)

                print("Merkle proof valid:", valid)

            except (ValueError, IndexError):

                print("Invalid block or record index.")

        
        elif choice == "0":

            print("Goodbye.")

            break

        else:

            print("Unknown option.")


if __name__ == "__main__":

    main()
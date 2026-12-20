from blockchain.merkle import merkle_root

from blockchain.block import calculate_block_hash


def verify_chain(blocks):

    if not blocks:

        return False, "Blockchain has no genesis block"

    for index, block in enumerate(blocks):

        header = block.get("header", {})

        
        if header.get("index") != index:

            return False, f"Block {index}: wrong block number"

    
        if index == 0:

            if header.get("previous_hash") != "0" * 64:

                return False, "Block 0: wrong previous hash"

        elif header.get("previous_hash") != blocks[index - 1].get("hash"):

            return False, f"Block {index}: wrong previous hash"

        
        try:

            calculated_root = merkle_root(block["records"])

        except (KeyError, ValueError):

            return False, f"Block {index}: invalid records"

        if calculated_root != header.get("merkle_root"):

            return False, f"Block {index}: wrong Merkle root"

        
        calculated_hash = calculate_block_hash(header)

        if calculated_hash != block.get("hash"):

            return False, f"Block {index}: wrong block hash"

    
        if index > 0 and not calculated_hash.startswith("00"):

            return False, f"Block {index}: Proof of Work is invalid"

    return True, "Blockchain is valid"
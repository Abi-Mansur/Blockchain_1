from hash_function.sha256 import sha256


def merkle_levels(records):

    if not records:
        raise ValueError("A Merkle tree needs at least one record")

    level = [sha256(record) for record in records]

    levels = [level]

    while len(level) > 1:

        if len(level) % 2 == 1:
            level = level + [level[-1]]

        level = [
            sha256(level[i] + level[i + 1])
            for i in range(0, len(level), 2)
        ]

        levels.append(level)

    return levels


def merkle_root(records):

    return merkle_levels(records)[-1][0]


def merkle_proof(records, record_index):

    levels = merkle_levels(records)

    if record_index < 0 or record_index >= len(records):
        raise IndexError("Record index is out of range")

    proof = []

    index = record_index

    for level in levels[:-1]:

        if len(level) % 2 == 1:
            level = level + [level[-1]]

        sibling_index = index - 1 if index % 2 else index + 1

        proof.append({
            "hash": level[sibling_index],
            "side": "left" if index % 2 else "right"
        })

        index //= 2

    return proof


def verify_merkle_proof(record, proof, expected_root):

    current = sha256(record)

    for item in proof:

        if item["side"] == "left":

            current = sha256(
                item["hash"] + current
            )

        else:

            current = sha256(
                current + item["hash"]
            )

    return current == expected_root
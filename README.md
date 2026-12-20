# Blockchain Assignment 1

A simple blockchain implementation in Python demonstrating SHA-256 hashing, Merkle Trees, Proof of Work, block mining, and blockchain verification.

## Features

- **SHA-256:** Custom implementation of the SHA-256 hashing algorithm.
- **Avalanche Effect:** Demonstrates how a small input change affects the resulting hash.
- **Merkle Tree:** Builds a Merkle Tree and calculates its Merkle Root.
- **Merkle Proof:** Generates and verifies proofs of record inclusion.
- **Block Structure:** Stores block data, timestamps, hashes, and mining information.
- **Proof of Work:** Mines blocks by searching for a nonce that satisfies a difficulty requirement.
- **Blockchain Verification:** Checks block integrity and validates the chain.
- **JSON Storage:** Saves blockchain data locally in a JSON file.
- **Unit Tests:** Includes automated tests for the main blockchain components.

## Project Structure

```text
Blockchain_1/
│
├── hash_function/
│   └── sha256.py
│
├── blockchain/
│   ├── merkle.py
│   ├── block.py
│   ├── storage.py
│   ├── mining.py
│   └── verification.py
│
├── tests/
│   └── test_blockchain.py
│
├── main.py
└── README.md
```

## Requirements

- Python 3.9 or newer
- No external Python packages are required.

## Installation

1. Download or clone the project.
2. Open the project folder in a terminal.
3. Make sure Python is installed:

```powershell
py --version
```

## Running the Project

Run the main application:

```powershell
py main.py
```

The application provides a menu for interacting with the blockchain.

## Running Tests

To execute the automated tests, run:

```powershell
py -m unittest discover -s tests -v
```

The `-v` option displays detailed information about each test.

## Main Components

### 1. SHA-256 Hashing

The project implements SHA-256 without relying on Python's built-in hashing library.

It includes:
- Message padding
- 512-bit block processing
- Message schedule expansion
- 64 compression rounds
- Final hash generation

### 2. Merkle Tree

The Merkle Tree organizes record hashes into multiple levels.

Each pair of hashes is concatenated and hashed to create a parent node. If a level contains an odd number of hashes, the last hash is duplicated.

The final hash is called the **Merkle Root**.

### 3. Block

Each block contains information such as:
- Block index
- Timestamp
- Records
- Merkle Root
- Previous block hash
- Nonce
- Miner information
- Block hash

### 4. Mining

The mining module implements a basic Proof of Work mechanism.

The miner repeatedly changes the nonce until the block hash satisfies the required difficulty condition.

The current difficulty requires the hash to start with `00`.

### 5. Blockchain Verification

The verification module checks:
- Block indexes
- Previous block hashes
- Merkle Roots
- Block hashes
- Proof of Work requirements

### 6. Storage

The blockchain is stored locally in `chain.json`.

The storage module handles saving and loading blockchain data.


## Technologies Used

- Python
- SHA-256
- Merkle Trees
- Proof of Work
- JSON
- Unit Testing
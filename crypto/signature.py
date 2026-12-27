from hash_function.sha256 import sha256
from crypto.rsa import (
    decrypt_number,
    encrypt_number,
    parse_key,
)


def sign(message, private_key):
    d, n = parse_key(private_key)
    h = int(sha256(message), 16)
    if h >= n:
        h = h % n
    sig_int = decrypt_number(h, (d, n))
    return f"{sig_int:x}"


def verify(message, signature, public_key):
    try:
        e, n = parse_key(public_key)
        if isinstance(signature, str):
            sig_int = int(signature, 16)
        else:
            sig_int = int(signature)
        if sig_int < 0 or sig_int >= n:
            return False
        h = int(sha256(message), 16)
        if h >= n:
            h = h % n
        recovered = encrypt_number(sig_int, (e, n))
        return recovered == h
    except (ValueError, TypeError):
        return False
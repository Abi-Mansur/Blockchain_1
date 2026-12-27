import random


SMALL_PRIMES = (
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59,
    61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113, 127, 131,
    137, 139, 149, 151, 157, 163, 167, 173, 179, 181, 191, 193, 197,
    199, 211, 223, 227, 229, 233, 239, 241, 251,
)


def mod_pow(base, exp, mod):
    if mod <= 0:
        raise ValueError("Modulus must be positive")
    if exp < 0:
        raise ValueError("Exponent must be non-negative")
    result = 1
    base = base % mod
    while exp > 0:
        if exp & 1:
            result = (result * base) % mod
        exp >>= 1
        base = (base * base) % mod
    return result


def gcd(a, b):
    a = abs(a)
    b = abs(b)
    while b != 0:
        a, b = b, a % b
    return a


def extended_gcd(a, b):
    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1
    while r != 0:
        quotient = old_r // r
        old_r, r = r, old_r - quotient * r
        old_s, s = s, old_s - quotient * s
        old_t, t = t, old_t - quotient * t
    return old_r, old_s, old_t


def mod_inverse(a, mod):
    if mod <= 0:
        raise ValueError("Modulus must be positive")
    g, x, _ = extended_gcd(a % mod, mod)
    if g != 1:
        raise ValueError("Modular inverse does not exist")
    return x % mod


def is_prime_miller_rabin(candidate, rounds=40):
    if candidate < 2:
        return False
    for prime in SMALL_PRIMES:
        if candidate == prime:
            return True
        if candidate % prime == 0:
            return False
    d = candidate - 1
    s = 0
    while (d & 1) == 0:
        d >>= 1
        s += 1
    for r in range(rounds):
        a = 2 if r == 0 else random.randrange(2, candidate - 1)
        x = mod_pow(a, d, candidate)
        if x == 1 or x == candidate - 1:
            continue
        for _ in range(s - 1):
            x = mod_pow(x, 2, candidate)
            if x == candidate - 1:
                break
        else:
            return False
    return True


def generate_prime(bits=256):
    if bits < 16:
        raise ValueError("Prime size must be at least 16 bits")
    while True:
        candidate = random.getrandbits(bits)
        candidate |= (1 << (bits - 1)) | (1 << (bits - 2)) | 1
        if is_prime_miller_rabin(candidate):
            return candidate


def generate_keys(bits=512):
    if bits < 32:
        raise ValueError("Key size must be at least 32 bits")
    half_bits = bits // 2
    other_bits = bits - half_bits
    while True:
        p = generate_prime(half_bits)
        q = generate_prime(other_bits)
        if p == q:
            continue
        n = p * q
        if n.bit_length() < bits:
            continue
        phi = (p - 1) * (q - 1)
        e = 65537 if 65537 < phi else 17
        if gcd(e, phi) != 1:
            e = 3
            while e < phi and gcd(e, phi) != 1:
                e += 2
        d = mod_inverse(e, phi)
        public_key = f"{e:x}:{n:x}"
        private_key = f"{d:x}:{n:x}"
        return public_key, private_key


def parse_key(key):
    if isinstance(key, str):
        parts = key.strip().split(":")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise ValueError("Invalid key format")
        return int(parts[0], 16), int(parts[1], 16)
    if isinstance(key, (tuple, list)) and len(key) == 2:
        return int(key[0]), int(key[1])
    raise ValueError("Unsupported key format")


def encrypt_number(number, public_key):
    e, n = parse_key(public_key)
    if number < 0 or number >= n:
        raise ValueError("Message integer must satisfy 0 <= m < n")
    return mod_pow(number, e, n)


def decrypt_number(cipher, private_key):
    d, n = parse_key(private_key)
    if cipher < 0 or cipher >= n:
        raise ValueError("Cipher integer must satisfy 0 <= c < n")
    return mod_pow(cipher, d, n)


def encrypt(message, public_key):
    e, n = parse_key(public_key)
    if isinstance(message, int) and not isinstance(message, bool):
        return encrypt_number(message, (e, n))
    if isinstance(message, str):
        raw = message.encode("utf-8")
    elif isinstance(message, (bytes, bytearray)):
        raw = bytes(message)
    else:
        raise TypeError("message must be str, bytes, or int")
    chunk_size = (n.bit_length() - 1) // 8 - 1
    if chunk_size < 1:
        raise ValueError("Modulus is too small for byte-chunk encryption")
    chunks = [raw[i:i + chunk_size] for i in range(0, len(raw), chunk_size)]
    if not chunks:
        chunks = [b""]
    cipher_blocks = []
    for chunk in chunks:
        framed = b"\x01" + chunk
        num = int.from_bytes(framed, "big")
        cipher_blocks.append(encrypt_number(num, (e, n)))
    return cipher_blocks


def decrypt(ciphertext, private_key):
    d, n = parse_key(private_key)
    if isinstance(ciphertext, int) and not isinstance(ciphertext, bool):
        return decrypt_number(ciphertext, (d, n))
    out_bytes = bytearray()
    for cipher_num in ciphertext:
        if not (0 <= cipher_num < n):
            out_bytes.extend(b"?")
            continue
        num = decrypt_number(cipher_num, (d, n))
        byte_len = (num.bit_length() + 7) // 8
        block = num.to_bytes(byte_len, "big") if byte_len > 0 else b""
        if block and block[0] == 1:
            out_bytes.extend(block[1:])
        else:
            out_bytes.extend(block)
    return out_bytes.decode("utf-8", errors="replace")
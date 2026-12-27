import random  

SMALL_PRIMES_LM = (  
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59,  
    61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113, 127, 131,  
    137, 139, 149, 151, 157, 163, 167, 173, 179, 181, 191, 193, 197,  
    199, 211, 223, 227, 229, 233, 239, 241, 251,  
)  


def mod_pow_lm(base_lm, exp_lm, mod_lm):  
    if mod_lm <= 0:  
        raise ValueError("Modulus must be positive")  
    if exp_lm < 0:  
        raise ValueError("Exponent must be non-negative")  
    result_lm = 1  
    base_lm = base_lm % mod_lm  
    while exp_lm > 0:  
        if exp_lm & 1:  
            result_lm = (result_lm * base_lm) % mod_lm  
        exp_lm >>= 1  
        base_lm = (base_lm * base_lm) % mod_lm  
    return result_lm  


def gcd_lm(a_lm, b_lm):  
    a_lm = abs(a_lm)  
    b_lm = abs(b_lm)  
    while b_lm != 0:  
        a_lm, b_lm = b_lm, a_lm % b_lm  
    return a_lm  


def extended_gcd_lm(a_lm, b_lm):  
    old_r_lm, r_lm = a_lm, b_lm  
    old_s_lm, s_lm = 1, 0  
    old_t_lm, t_lm = 0, 1  
    while r_lm != 0:  
        quotient_lm = old_r_lm // r_lm  
        old_r_lm, r_lm = r_lm, old_r_lm - quotient_lm * r_lm  
        old_s_lm, s_lm = s_lm, old_s_lm - quotient_lm * s_lm  
        old_t_lm, t_lm = t_lm, old_t_lm - quotient_lm * t_lm  
    return old_r_lm, old_s_lm, old_t_lm  


def mod_inverse_lm(a_lm, mod_lm):  
    if mod_lm <= 0:  
        raise ValueError("Modulus must be positive")  
    g_lm, x_lm, _ = extended_gcd_lm(a_lm % mod_lm, mod_lm)  
    if g_lm != 1:  
        raise ValueError("Modular inverse does not exist")  
    return x_lm % mod_lm  


def is_prime_miller_rabin_lm(candidate_lm, rounds_lm=40):  
    if candidate_lm < 2:  
        return False  
    for prime_lm in SMALL_PRIMES_LM:  
        if candidate_lm == prime_lm:  
            return True  
        if candidate_lm % prime_lm == 0:  
            return False  
    d_lm = candidate_lm - 1  
    s_lm = 0  
    while (d_lm & 1) == 0:  
        d_lm >>= 1  
        s_lm += 1  
    for round_lm in range(rounds_lm):  
        a_lm = 2 if round_lm == 0 else random.randrange(2, candidate_lm - 1)  
        x_lm = mod_pow_lm(a_lm, d_lm, candidate_lm)  
        if x_lm == 1 or x_lm == candidate_lm - 1:  
            continue  
        for _ in range(s_lm - 1):  
            x_lm = mod_pow_lm(x_lm, 2, candidate_lm)  
            if x_lm == candidate_lm - 1:  
                break  
        else:  
            return False  
    return True  


def generate_prime_lm(bits_lm=256):  
    if bits_lm < 16:  
        raise ValueError("Prime size must be at least 16 bits")  
    while True:  
        candidate_lm = random.getrandbits(bits_lm)  
        candidate_lm |= (1 << (bits_lm - 1)) | (1 << (bits_lm - 2)) | 1  
        if is_prime_miller_rabin_lm(candidate_lm):  
            return candidate_lm  


def generate_keys_lm(bits_lm=512):  
    if bits_lm < 32:  
        raise ValueError("Key size must be at least 32 bits")  
    half_bits_lm = bits_lm // 2  
    other_bits_lm = bits_lm - half_bits_lm  
    while True:  
        p_lm = generate_prime_lm(half_bits_lm)  
        q_lm = generate_prime_lm(other_bits_lm)  
        if p_lm == q_lm:  
            continue  
        n_lm = p_lm * q_lm  
        if n_lm.bit_length() < bits_lm:  
            continue  
        phi_lm = (p_lm - 1) * (q_lm - 1)  
        e_lm = 65537 if 65537 < phi_lm else 17  
        if gcd_lm(e_lm, phi_lm) != 1:  
            e_lm = 3  
            while e_lm < phi_lm and gcd_lm(e_lm, phi_lm) != 1:  
                e_lm += 2  
        d_lm = mod_inverse_lm(e_lm, phi_lm)  
        public_key_lm = f"{e_lm:x}:{n_lm:x}"  
        private_key_lm = f"{d_lm:x}:{n_lm:x}"  
        return public_key_lm, private_key_lm  


def parse_key_lm(key_lm):  
    if isinstance(key_lm, str):  
        parts_lm = key_lm.strip().split(":")  
        if len(parts_lm) != 2 or not parts_lm[0] or not parts_lm[1]:  
            raise ValueError("Invalid key format")  
        return int(parts_lm[0], 16), int(parts_lm[1], 16)  
    if isinstance(key_lm, (tuple, list)) and len(key_lm) == 2:  
        return int(key_lm[0]), int(key_lm[1])  
    raise ValueError("Unsupported key format")  


def encrypt_number_lm(number_lm, public_key_lm):  
    e_lm, n_lm = parse_key_lm(public_key_lm)  
    if number_lm < 0 or number_lm >= n_lm:  
        raise ValueError("Message integer must satisfy 0 <= m < n")  
    return mod_pow_lm(number_lm, e_lm, n_lm)  


def decrypt_number_lm(cipher_lm, private_key_lm):  
    d_lm, n_lm = parse_key_lm(private_key_lm)  
    if cipher_lm < 0 or cipher_lm >= n_lm:  
        raise ValueError("Cipher integer must satisfy 0 <= c < n")  
    return mod_pow_lm(cipher_lm, d_lm, n_lm)  


def encrypt_lm(message_lm, public_key_lm):  
    e_lm, n_lm = parse_key_lm(public_key_lm)  
    if isinstance(message_lm, int) and not isinstance(message_lm, bool):  
        return encrypt_number_lm(message_lm, (e_lm, n_lm))  
    if isinstance(message_lm, str):  
        raw_lm = message_lm.encode("utf-8")  
    elif isinstance(message_lm, (bytes, bytearray)):  
        raw_lm = bytes(message_lm)  
    else:  
        raise TypeError("message_lm must be str, bytes, or int")  
    chunk_size_lm = (n_lm.bit_length() - 1) // 8 - 1  
    if chunk_size_lm < 1:  
        raise ValueError("Modulus is too small for byte-chunk encryption")  
    chunks_lm = [raw_lm[i_lm:i_lm + chunk_size_lm] for i_lm in range(0, len(raw_lm), chunk_size_lm)]  
    if not chunks_lm:  
        chunks_lm = [b""]  
    cipher_blocks_lm = []  
    for chunk_lm in chunks_lm:  
        framed_lm = b"\x01" + chunk_lm  
        num_lm = int.from_bytes(framed_lm, "big")  
        cipher_blocks_lm.append(encrypt_number_lm(num_lm, (e_lm, n_lm)))  
    return cipher_blocks_lm  


def decrypt_lm(ciphertext_lm, private_key_lm):  
    d_lm, n_lm = parse_key_lm(private_key_lm)  
    if isinstance(ciphertext_lm, int) and not isinstance(ciphertext_lm, bool):  
        return decrypt_number_lm(ciphertext_lm, (d_lm, n_lm))  
    out_bytes_lm = bytearray()  
    for cipher_num_lm in ciphertext_lm:  
        if not (0 <= cipher_num_lm < n_lm):  
            out_bytes_lm.extend(b"?")  
            continue  
        num_lm = decrypt_number_lm(cipher_num_lm, (d_lm, n_lm))  
        byte_len_lm = (num_lm.bit_length() + 7) // 8  
        block_lm = num_lm.to_bytes(byte_len_lm, "big") if byte_len_lm > 0 else b""  
        if block_lm and block_lm[0] == 1:  
            out_bytes_lm.extend(block_lm[1:])  
        else:  
            out_bytes_lm.extend(block_lm)  
    return out_bytes_lm.decode("utf-8", errors="replace")  

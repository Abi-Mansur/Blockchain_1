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



#!/usr/bin/env python3
"""
RSA Cryptography Demonstration
==============================

A pure-Python implementation of RSA encryption, decryption, signing, and
verification — built from first principles to illustrate the mathematics.

RSA relies on three key mathematical insights:
  1. It's easy to multiply two large primes, but hard to factor the product.
  2. Fermat's Little Theorem: a^(p-1) ≡ 1 (mod p) for prime p and gcd(a,p)=1.
  3. The Extended Euclidean Algorithm efficiently computes modular inverses.

No external dependencies — only the Python standard library.
"""

import math
import secrets
import sys


# ---------------------------------------------------------------------------
# 1. Modular Exponentiation (Square-and-Multiply)
# ---------------------------------------------------------------------------

def power_mod(base: int, exp: int, mod: int) -> int:
    """
    Compute (base ** exp) % mod efficiently using the square-and-multiply
    (binary exponentiation) algorithm.

    Naïve exponentiation would require O(exp) multiplications and produce
    astronomically large intermediate values.  Square-and-multiply works in
    O(log exp) multiplications, keeping every intermediate value < mod².

    Algorithm outline — process the exponent bit-by-bit from MSB to LSB:
        result = 1
        for each bit b_i of exp (high to low):
            result = result² mod m          # square step
            if b_i == 1:
                result = result * base mod m  # multiply step

    Correctness follows from the identity:
        base^exp = base^(b_k · 2^k + ... + b_0 · 2^0)
                 = ∏ base^(b_i · 2^i)

    Python provides built-in pow(base, exp, mod) that uses the same idea
    (implemented in C for speed).  We implement it from scratch here to
    show the math, then use the built-in in the actual RSA functions.
    """
    if mod == 1:
        return 0

    # Ensure non-negative values
    base = base % mod
    result = 1

    while exp > 0:
        # If the current lowest bit of exp is 1, multiply result by base
        if exp & 1:
            result = (result * base) % mod
        # Square the base for the next bit position
        base = (base * base) % mod
        # Shift exponent right by one bit (move to next bit)
        exp >>= 1

    return result


# ---------------------------------------------------------------------------
# 2. Miller-Rabin Primality Test
# ---------------------------------------------------------------------------

def miller_rabin(n: int, k: int = 20) -> bool:
    """
    Probabilistic primality test using the Miller-Rabin algorithm.

    Background — Fermat's Little Theorem
    -------------------------------------
    If p is prime and gcd(a, p) = 1, then:
        a^(p-1) ≡ 1  (mod p)

    So if a^(n-1) ≢ 1 (mod n), then n is definitely composite.  However,
    the converse is NOT true: some composites n satisfy a^(n-1) ≡ 1 (mod n)
    for ALL a coprime to n.  These are called *Carmichael numbers* (e.g. 561).

    Miller-Rabin strengthens the Fermat test by exploiting an additional
    property of primes.  Write n - 1 = 2^r · d  (d odd).  For prime n and
    any witness a with 1 < a < n-1, at least one of the following holds:
        (i)   a^d ≡ 1 (mod n)
        (ii)  a^(d · 2^j) ≡ -1 (mod n)  for some 0 ≤ j < r

    This is because in ℤ/nℤ with n prime the only square roots of 1 are
    ±1.  If we square a^d repeatedly, we must hit -1 before reaching +1
    (unless we started at +1).

    If neither (i) nor (ii) holds for a randomly chosen a, then n is
    definitely composite.  Each round eliminates ≥75% of liars, so after
    k rounds the probability of a false positive is at most 4^(-k).

    Parameters
    ----------
    n : int   — the number to test
    k : int   — number of independent random witnesses (default 20,
                 giving error probability < 4^(-20) ≈ 10^(-12))

    Returns
    -------
    bool — True if n is *probably* prime, False if *definitely* composite.
    """
    # Handle small / trivial cases
    if n < 2:
        return False
    if n == 2 or n == 3:
        return True
    if n % 2 == 0:
        return False

    # Write n - 1 as 2^r · d with d odd
    r, d = 0, n - 1
    while d % 2 == 0:
        r += 1
        d //= 2
    # Now n - 1 == 2^r * d, and d is odd

    # Witness loop — each iteration is an independent probabilistic test
    for _ in range(k):
        # Pick a random witness in [2, n - 2]
        a = secrets.randbelow(n - 3) + 2  # range [2, n-2]

        # Compute a^d mod n
        x = pow(a, d, n)

        # Check condition (i): a^d ≡ 1 (mod n)
        if x == 1 or x == n - 1:
            continue  # this witness is consistent with n being prime

        # Repeated squaring: check condition (ii) for j = 1, ..., r-1
        composite = True
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                composite = False
                break  # found a^(d·2^j) ≡ -1 (mod n); consistent with prime

        if composite:
            return False  # n is definitely composite

    return True  # n is probably prime


# ---------------------------------------------------------------------------
# 3. Prime Generation
# ---------------------------------------------------------------------------

def generate_prime(bits: int = 512) -> int:
    """
    Generate a random probable prime of the specified bit length.

    Strategy:
        1. Use `secrets.randbits()` for cryptographic-quality randomness.
        2. Set the high bit to guarantee the number has exactly `bits` bits.
        3. Set the low bit to make it odd (even numbers > 2 aren't prime).
        4. Test with Miller-Rabin; if composite, pick a new random candidate.

    By the Prime Number Theorem the density of primes near N is ~1/ln(N).
    For 512-bit numbers, ln(2^512) ≈ 355, so on average we test ~177 odd
    candidates before finding a prime (since we skip evens).

    Parameters
    ----------
    bits : int — desired bit length of the prime (default 512)

    Returns
    -------
    int — a probable prime with exactly `bits` bits.
    """
    while True:
        # Generate a random number with exactly `bits` bits
        candidate = secrets.randbits(bits)
        # Set the highest bit to ensure the number is `bits` bits long
        candidate |= (1 << (bits - 1))
        # Set the lowest bit to make it odd
        candidate |= 1

        if miller_rabin(candidate, k=20):
            return candidate


# ---------------------------------------------------------------------------
# 4. Extended Euclidean Algorithm
# ---------------------------------------------------------------------------

def extended_gcd(a: int, b: int) -> tuple[int, int, int]:
    """
    Extended Euclidean Algorithm.

    Returns (gcd, x, y) such that:
        a · x + b · y = gcd(a, b)

    This is Bézout's Identity: for any integers a and b (not both zero),
    there exist integers x, y (called Bézout coefficients) satisfying the
    equation above.  The extended GCD computes them alongside the GCD.

    The algorithm is a straightforward extension of Euclid's GCD algorithm.
    Recall Euclid's algorithm:
        gcd(a, 0) = a
        gcd(a, b) = gcd(b, a mod b)

    We track the linear combination at each step.  If the recursive call
    gives us gcd = b·x₁ + (a mod b)·y₁, then since a mod b = a - (a//b)·b:
        gcd = b·x₁ + (a - (a//b)·b)·y₁
            = a·y₁ + b·(x₁ - (a//b)·y₁)

    So the Bézout coefficients for (a, b) are:
        x = y₁
        y = x₁ - (a // b) · y₁

    We implement this iteratively to avoid deep recursion for large inputs.
    """
    if a == 0:
        return b, 0, 1
    if b == 0:
        return a, 1, 0

    old_r, r = a, b
    old_s, s = 1, 0
    old_t, t = 0, 1

    while r != 0:
        quotient = old_r // r
        old_r, r = r, old_r - quotient * r
        old_s, s = s, old_s - quotient * s
        old_t, t = t, old_t - quotient * t

    # old_r = gcd, old_s = x, old_t = y
    # Verify: a * old_s + b * old_t == old_r
    return old_r, old_s, old_t


# ---------------------------------------------------------------------------
# 5. Modular Multiplicative Inverse
# ---------------------------------------------------------------------------

def mod_inverse(e: int, phi: int) -> int:
    """
    Compute the modular multiplicative inverse of e modulo phi.

    That is, find d such that:
        e · d ≡ 1  (mod phi)

    This is equivalent to finding Bézout coefficient x in:
        e · x + phi · y = gcd(e, phi) = 1

    The inverse exists if and only if gcd(e, phi) = 1.  If it does not
    exist, we raise a ValueError.

    Parameters
    ----------
    e   : int — the value to invert
    phi : int — the modulus

    Returns
    -------
    int — d such that (e * d) % phi == 1

    Raises
    ------
    ValueError — if e and phi are not coprime (inverse doesn't exist)
    """
    gcd, x, _ = extended_gcd(e % phi, phi)

    if gcd != 1:
        raise ValueError(
            f"Modular inverse does not exist: gcd({e}, {phi}) = {gcd} ≠ 1"
        )

    return x % phi


# ---------------------------------------------------------------------------
# 6. RSA Key Generation
# ---------------------------------------------------------------------------

def generate_keypair(bits: int = 1024) -> tuple[tuple[int, int], tuple[int, int]]:
    """
    Generate an RSA public/private key pair.

    Steps:
        1. Generate two distinct primes p and q, each of bits/2 bit length.
        2. Compute the public modulus:  n = p · q
        3. Compute Carmichael's totient:  λ(n) = lcm(p−1, q−1)
           — This is more correct than Euler's φ(n) = (p−1)(q−1) because
             the RSA requirement is e·d ≡ 1 (mod λ(n)), which is a weaker
             (and sufficient) condition.  Using λ(n) yields a smaller d,
             which is mathematically tighter.
        4. Choose public exponent e = 65537 (standard choice: it's prime,
           and its binary representation 10000000000000001 has only two 1-bits,
           making modular exponentiation fast).
        5. Compute private exponent:  d = e⁻¹ mod λ(n)
        6. Return public_key = (n, e), private_key = (n, d).

    Parameters
    ----------
    bits : int — total bit length of the modulus n (default 1024)

    Returns
    -------
    (public_key, private_key) where each key is a tuple (n, exponent).
    """
    half_bits = bits // 2

    # Step 1: Generate two distinct primes
    p = generate_prime(half_bits)
    q = generate_prime(half_bits)
    while q == p:
        q = generate_prime(half_bits)

    # Step 2: Public modulus
    n = p * q

    # Step 3: Carmichael's totient function λ(n) = lcm(p-1, q-1)
    # lcm(a, b) = |a · b| / gcd(a, b)
    p1, q1 = p - 1, q - 1
    lambda_n = (p1 * q1) // math.gcd(p1, q1)

    # Step 4: Public exponent — 65537 is the standard choice
    e = 65537

    # Verify e and λ(n) are coprime (they must be for the inverse to exist)
    if math.gcd(e, lambda_n) != 1:
        # Extremely unlikely with e = 65537, but handle it for correctness
        raise RuntimeError(
            f"e={e} is not coprime with λ(n)={lambda_n}. "
            "Regenerate with different primes."
        )

    # Step 5: Private exponent
    d = mod_inverse(e, lambda_n)

    # Step 6: Return key pair
    public_key = (n, e)
    private_key = (n, d)
    return public_key, private_key


# ---------------------------------------------------------------------------
# 7 & 8. Encryption and Decryption
# ---------------------------------------------------------------------------

def encrypt(plaintext_int: int, public_key: tuple[int, int]) -> int:
    """
    RSA encryption:  c = m^e mod n

    The plaintext integer m must satisfy 0 ≤ m < n.  In practice, m is
    typically a symmetric key or a padded hash, not raw text.

    Parameters
    ----------
    plaintext_int : int          — message as an integer, 0 ≤ m < n
    public_key    : (int, int)   — (n, e)

    Returns
    -------
    int — the ciphertext c
    """
    n, e = public_key
    if plaintext_int < 0 or plaintext_int >= n:
        raise ValueError(f"Plaintext must be in range [0, {n})")
    return pow(plaintext_int, e, n)


def decrypt(ciphertext_int: int, private_key: tuple[int, int]) -> int:
    """
    RSA decryption:  m = c^d mod n

    Correctness proof sketch (using Carmichael's theorem):
        c^d = (m^e)^d = m^(e·d) mod n
        Since e·d ≡ 1 (mod λ(n)), we have e·d = 1 + k·λ(n) for some k.
        By Carmichael's theorem, m^λ(n) ≡ 1 (mod n) when gcd(m,n)=1.
        Therefore m^(e·d) = m · (m^λ(n))^k ≡ m · 1^k = m (mod n).

    Parameters
    ----------
    ciphertext_int : int          — the ciphertext c
    private_key    : (int, int)   — (n, d)

    Returns
    -------
    int — the recovered plaintext m
    """
    n, d = private_key
    return pow(ciphertext_int, d, n)


# ---------------------------------------------------------------------------
# 9 & 10. Digital Signatures
# ---------------------------------------------------------------------------

def sign(message_int: int, private_key: tuple[int, int]) -> int:
    """
    RSA signature generation:  s = m^d mod n

    In real RSA signatures, m would be the hash of the message (with proper
    padding, e.g. PKCS#1 v1.5 or PSS).  Here we sign the integer directly.

    Parameters
    ----------
    message_int : int          — message (or its hash) as an integer
    private_key : (int, int)   — (n, d)

    Returns
    -------
    int — the signature s
    """
    n, d = private_key
    if message_int < 0 or message_int >= n:
        raise ValueError(f"Message must be in range [0, {n})")
    return pow(message_int, d, n)


def verify(message_int: int, signature: int, public_key: tuple[int, int]) -> bool:
    """
    RSA signature verification:  check that m ≡ s^e (mod n)

    The verifier raises s to the public exponent e.  If the result matches
    the original message (or hash), the signature is valid — only the holder
    of the private key d could have produced s such that s^e ≡ m.

    Parameters
    ----------
    message_int : int          — the original message integer
    signature   : int          — the signature s
    public_key  : (int, int)   — (n, e)

    Returns
    -------
    bool — True if the signature is valid
    """
    n, e = public_key
    return message_int == pow(signature, e, n)


# ---------------------------------------------------------------------------
# 11. Text ↔ Integer Conversion
# ---------------------------------------------------------------------------

def text_to_int(text: str) -> int:
    """
    Convert a UTF-8 string to a positive integer.

    Encodes the string as UTF-8 bytes, then interprets those bytes as a
    big-endian unsigned integer.

    Example: "Hi" → bytes b'Hi' → 0x4869 → 18537
    """
    return int.from_bytes(text.encode("utf-8"), byteorder="big")


def int_to_text(num: int) -> str:
    """
    Convert a positive integer back to a UTF-8 string.

    Determines the number of bytes needed, converts the integer to big-endian
    bytes, then decodes as UTF-8.
    """
    if num == 0:
        return ""
    byte_length = (num.bit_length() + 7) // 8
    return num.to_bytes(byte_length, byteorder="big").decode("utf-8")


# ---------------------------------------------------------------------------
# 12. Main Demo
# ---------------------------------------------------------------------------

def main():
    """Comprehensive educational demonstration of RSA cryptography."""

    print("=" * 72)
    print("  RSA CRYPTOGRAPHY — A Mathematical Demonstration")
    print("=" * 72)

    # --- Demo 1: Custom power_mod vs built-in pow ---
    print("\n┌─────────────────────────────────────────────────┐")
    print("│  1. Modular Exponentiation (Square-and-Multiply) │")
    print("└─────────────────────────────────────────────────┘")
    base, exp, mod = 7, 256, 13
    custom = power_mod(base, exp, mod)
    builtin = pow(base, exp, mod)
    print(f"  power_mod({base}, {exp}, {mod})  = {custom}")
    print(f"  built-in pow({base}, {exp}, {mod}) = {builtin}")
    print(f"  Match: {custom == builtin} ✓" if custom == builtin else "  MISMATCH ✗")

    # Larger test
    base2, exp2, mod2 = 123456789, 987654321, 1000000007
    custom2 = power_mod(base2, exp2, mod2)
    builtin2 = pow(base2, exp2, mod2)
    print(f"\n  power_mod({base2}, {exp2}, {mod2}) = {custom2}")
    print(f"  built-in pow(...)                          = {builtin2}")
    print(f"  Match: {custom2 == builtin2} ✓" if custom2 == builtin2 else "  MISMATCH ✗")

    # --- Demo 2: Miller-Rabin Primality Test ---
    print("\n┌─────────────────────────────────────────────────┐")
    print("│  2. Miller-Rabin Primality Testing               │")
    print("└─────────────────────────────────────────────────┘")

    known_primes = [2, 3, 5, 13, 101, 104729, 2_147_483_647]
    print("  Known primes:")
    for p in known_primes:
        result = miller_rabin(p)
        status = "✓ prime" if result else "✗ WRONG"
        print(f"    {p:>15,}  →  {status}")

    known_composites = [4, 9, 15, 100, 1_000_000, 2_147_483_646]
    print("\n  Known composites:")
    for c in known_composites:
        result = miller_rabin(c)
        status = "✓ composite" if not result else "✗ WRONG (false positive!)"
        print(f"    {c:>15,}  →  {status}")

    # Carmichael numbers — these fool the basic Fermat test but NOT Miller-Rabin
    carmichael = [561, 1105, 1729, 2465, 2821, 6601, 8911]
    print("\n  Carmichael numbers (fool Fermat test, but Miller-Rabin catches them):")
    for c in carmichael:
        result = miller_rabin(c)
        status = "✓ correctly identified as composite" if not result \
            else "✗ FALSE POSITIVE"
        print(f"    {c:>6}  →  {status}")

    # --- Demo 3: Extended GCD ---
    print("\n┌─────────────────────────────────────────────────┐")
    print("│  3. Extended Euclidean Algorithm (Bézout)         │")
    print("└─────────────────────────────────────────────────┘")
    a, b = 240, 46
    g, x, y = extended_gcd(a, b)
    print(f"  extended_gcd({a}, {b}) = (gcd={g}, x={x}, y={y})")
    print(f"  Verification: {a}·{x} + {b}·{y} = {a * x + b * y}  (should be {g})")

    # --- Demo 4: Wikipedia RSA Worked Example ---
    print("\n┌─────────────────────────────────────────────────┐")
    print("│  4. Wikipedia RSA Worked Example (p=61, q=53)     │")
    print("└─────────────────────────────────────────────────┘")
    p_wiki, q_wiki = 61, 53
    n_wiki = p_wiki * q_wiki  # 3233
    e_wiki = 17
    # λ(n) = lcm(60, 52) = 780
    lambda_wiki = (p_wiki - 1) * (q_wiki - 1) // math.gcd(p_wiki - 1, q_wiki - 1)
    d_wiki = mod_inverse(e_wiki, lambda_wiki)

    print(f"  p = {p_wiki},  q = {q_wiki}")
    print(f"  n = p · q = {n_wiki}")
    print(f"  λ(n) = lcm({p_wiki - 1}, {q_wiki - 1}) = {lambda_wiki}")
    print(f"  e = {e_wiki}")
    print(f"  d = e⁻¹ mod λ(n) = {d_wiki}")
    print(f"  Verify: e · d mod λ(n) = {(e_wiki * d_wiki) % lambda_wiki}  (should be 1)")

    # Encrypt and decrypt m = 65
    m_wiki = 65
    pub_wiki = (n_wiki, e_wiki)
    priv_wiki = (n_wiki, d_wiki)
    c_wiki = encrypt(m_wiki, pub_wiki)
    m_recovered = decrypt(c_wiki, priv_wiki)
    print(f"\n  Plaintext m = {m_wiki}")
    print(f"  Ciphertext c = m^e mod n = {m_wiki}^{e_wiki} mod {n_wiki} = {c_wiki}")
    print(f"  Decrypted  m = c^d mod n = {c_wiki}^{d_wiki} mod {n_wiki} = {m_recovered}")
    print(f"  Round-trip: {'✓ success' if m_recovered == m_wiki else '✗ FAILED'}")

    # --- Demo 5: Full RSA Key Generation (512-bit for speed) ---
    print("\n┌─────────────────────────────────────────────────┐")
    print("│  5. Full RSA Key Generation (512-bit)             │")
    print("└─────────────────────────────────────────────────┘")
    print("  Generating 512-bit RSA keypair...")
    public_key, private_key = generate_keypair(bits=512)
    n_full, e_full = public_key
    _, d_full = private_key

    print(f"  Public modulus n  ({n_full.bit_length()} bits):")
    print(f"    {n_full}")
    print(f"  Public exponent e = {e_full}")
    print(f"  Private exponent d ({d_full.bit_length()} bits):")
    print(f"    {d_full}")

    # --- Demo 6: Encrypt / Decrypt a message string ---
    print("\n┌─────────────────────────────────────────────────┐")
    print("│  6. Encrypt and Decrypt a Message                 │")
    print("└─────────────────────────────────────────────────┘")
    message = "Hello, RSA! 🔐"
    m_int = text_to_int(message)
    print(f"  Original message : \"{message}\"")
    print(f"  As integer       : {m_int}")

    ciphertext = encrypt(m_int, public_key)
    print(f"  Ciphertext       : {ciphertext}")

    decrypted_int = decrypt(ciphertext, private_key)
    decrypted_msg = int_to_text(decrypted_int)
    print(f"  Decrypted integer: {decrypted_int}")
    print(f"  Decrypted message: \"{decrypted_msg}\"")
    match = message == decrypted_msg
    print(f"  Round-trip: {'✓ success' if match else '✗ FAILED'}")

    # --- Demo 7: Digital Signature ---
    print("\n┌─────────────────────────────────────────────────┐")
    print("│  7. Digital Signature (Sign and Verify)           │")
    print("└─────────────────────────────────────────────────┘")
    sign_message = "I owe you $100"
    sign_int = text_to_int(sign_message)
    print(f"  Message: \"{sign_message}\"")
    print(f"  As integer: {sign_int}")

    signature = sign(sign_int, private_key)
    print(f"  Signature: {signature}")

    valid = verify(sign_int, signature, public_key)
    print(f"  Verification: {'✓ valid signature' if valid else '✗ INVALID'}")

    # Tamper with the message and verify again
    tampered_int = text_to_int("I owe you $999")
    tampered_valid = verify(tampered_int, signature, public_key)
    print(f"\n  Tampered message: \"I owe you $999\"")
    print(f"  Verification: {'✗ correctly rejected' if not tampered_valid else '✓ WRONG — accepted tampered message!'}")

    print("\n" + "=" * 72)
    print("  Demo complete. All operations use pure Python mathematics.")
    print("=" * 72)


if __name__ == "__main__":
    main()

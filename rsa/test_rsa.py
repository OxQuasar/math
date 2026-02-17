#!/usr/bin/env python3
"""
Comprehensive unit tests for rsa_crypto.py
"""

import math
import unittest

from rsa_crypto import (
    decrypt,
    encrypt,
    extended_gcd,
    generate_keypair,
    generate_prime,
    int_to_text,
    miller_rabin,
    mod_inverse,
    power_mod,
    sign,
    text_to_int,
    verify,
)


class TestPowerMod(unittest.TestCase):
    """Test the custom square-and-multiply modular exponentiation."""

    def test_basic(self):
        self.assertEqual(power_mod(2, 10, 1000), pow(2, 10, 1000))

    def test_zero_exponent(self):
        self.assertEqual(power_mod(5, 0, 13), 1)

    def test_one_exponent(self):
        self.assertEqual(power_mod(7, 1, 13), 7)

    def test_mod_one(self):
        # Anything mod 1 is 0
        self.assertEqual(power_mod(999, 999, 1), 0)

    def test_large_values(self):
        base, exp, mod = 123456789, 987654321, 1000000007
        self.assertEqual(power_mod(base, exp, mod), pow(base, exp, mod))

    def test_base_larger_than_mod(self):
        self.assertEqual(power_mod(100, 3, 7), pow(100, 3, 7))

    def test_many_random_like_cases(self):
        """Test a variety of cases against Python's built-in."""
        cases = [
            (3, 13, 5),
            (7, 256, 13),
            (2, 1000, 17),
            (10, 100, 97),
            (2, 0, 5),
            (0, 5, 3),
            (1, 1000000, 7),
        ]
        for base, exp, mod in cases:
            with self.subTest(base=base, exp=exp, mod=mod):
                self.assertEqual(power_mod(base, exp, mod), pow(base, exp, mod))

    def test_fermat_little_theorem(self):
        """For prime p and 0 < a < p: a^(p-1) ≡ 1 (mod p)."""
        primes = [5, 7, 11, 13, 97, 101]
        for p in primes:
            for a in [2, 3, p - 1]:
                self.assertEqual(power_mod(a, p - 1, p), 1)


class TestMillerRabin(unittest.TestCase):
    """Test the Miller-Rabin primality test."""

    def test_small_primes(self):
        small_primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47]
        for p in small_primes:
            self.assertTrue(miller_rabin(p), f"{p} should be prime")

    def test_large_known_primes(self):
        # Mersenne prime M31 = 2^31 - 1
        self.assertTrue(miller_rabin(2_147_483_647))
        # A known large prime
        self.assertTrue(miller_rabin(104729))

    def test_small_composites(self):
        composites = [4, 6, 8, 9, 10, 12, 14, 15, 16, 18, 20, 21, 25, 27, 100]
        for c in composites:
            self.assertFalse(miller_rabin(c), f"{c} should be composite")

    def test_carmichael_numbers(self):
        """Carmichael numbers fool the Fermat test but NOT Miller-Rabin."""
        carmichael = [561, 1105, 1729, 2465, 2821, 6601, 8911, 10585, 15841]
        for c in carmichael:
            self.assertFalse(miller_rabin(c, k=20), f"{c} is Carmichael, should be composite")

    def test_edge_cases(self):
        self.assertFalse(miller_rabin(0))
        self.assertFalse(miller_rabin(1))
        self.assertFalse(miller_rabin(-5))
        self.assertTrue(miller_rabin(2))
        self.assertTrue(miller_rabin(3))

    def test_even_numbers(self):
        for n in [4, 6, 8, 10, 100, 1000]:
            self.assertFalse(miller_rabin(n))


class TestGeneratePrime(unittest.TestCase):
    """Test prime generation."""

    def test_bit_length(self):
        for bits in [32, 64, 128]:
            p = generate_prime(bits)
            self.assertEqual(p.bit_length(), bits,
                             f"Prime should have exactly {bits} bits, got {p.bit_length()}")

    def test_is_prime(self):
        """Generated numbers should pass Miller-Rabin."""
        for bits in [32, 64]:
            p = generate_prime(bits)
            self.assertTrue(miller_rabin(p, k=40),
                            f"Generated 'prime' {p} failed Miller-Rabin")

    def test_is_odd(self):
        for _ in range(5):
            p = generate_prime(64)
            self.assertTrue(p % 2 == 1, "Prime should be odd")


class TestExtendedGCD(unittest.TestCase):
    """Test the Extended Euclidean Algorithm."""

    def test_basic(self):
        g, x, y = extended_gcd(240, 46)
        self.assertEqual(g, math.gcd(240, 46))
        self.assertEqual(240 * x + 46 * y, g)

    def test_coprime(self):
        g, x, y = extended_gcd(35, 64)
        self.assertEqual(g, 1)
        self.assertEqual(35 * x + 64 * y, 1)

    def test_one_zero(self):
        g, x, y = extended_gcd(7, 0)
        self.assertEqual(g, 7)
        self.assertEqual(7 * x + 0 * y, 7)

    def test_zero_one(self):
        g, x, y = extended_gcd(0, 5)
        self.assertEqual(g, 5)
        self.assertEqual(0 * x + 5 * y, 5)

    def test_equal_values(self):
        g, x, y = extended_gcd(12, 12)
        self.assertEqual(g, 12)
        self.assertEqual(12 * x + 12 * y, 12)

    def test_bezout_identity_holds(self):
        """Bézout's identity: a*x + b*y = gcd(a,b)."""
        pairs = [(99, 78), (1071, 462), (270, 192), (65537, 3120)]
        for a, b in pairs:
            g, x, y = extended_gcd(a, b)
            self.assertEqual(g, math.gcd(a, b))
            self.assertEqual(a * x + b * y, g)

    def test_large_values(self):
        a = 2**100 + 7
        b = 2**80 + 3
        g, x, y = extended_gcd(a, b)
        self.assertEqual(g, math.gcd(a, b))
        self.assertEqual(a * x + b * y, g)


class TestModInverse(unittest.TestCase):
    """Test modular multiplicative inverse."""

    def test_basic(self):
        d = mod_inverse(17, 780)
        self.assertEqual((17 * d) % 780, 1)

    def test_e_65537(self):
        """Standard RSA exponent with a known totient."""
        phi = 3120  # (61-1)*(53-1) — Euler's totient for the wiki example
        # But we use Carmichael's: lcm(60,52) = 780
        lambda_n = 780
        d = mod_inverse(65537 % lambda_n, lambda_n)
        # 65537 mod 780 = 65537 - 84*780 = 65537 - 65520 = 17
        # so we need inverse of 17 mod 780
        self.assertEqual((65537 * d) % lambda_n, 1)

    def test_no_inverse(self):
        """gcd(e, phi) ≠ 1 should raise ValueError."""
        with self.assertRaises(ValueError):
            mod_inverse(6, 9)  # gcd(6,9) = 3

    def test_inverse_of_one(self):
        self.assertEqual(mod_inverse(1, 7), 1)

    def test_various(self):
        pairs = [(3, 11), (7, 20), (5, 18)]
        for e, m in pairs:
            d = mod_inverse(e, m)
            self.assertEqual((e * d) % m, 1)


class TestWikipediaExample(unittest.TestCase):
    """
    Test the classic Wikipedia RSA worked example:
        p = 61, q = 53, e = 17, m = 65
        Expected: n = 3233, λ(n) = 780, d = 413, c = 2790
    """

    def setUp(self):
        self.p, self.q = 61, 53
        self.n = self.p * self.q  # 3233
        self.e = 17
        p1, q1 = self.p - 1, self.q - 1
        self.lambda_n = (p1 * q1) // math.gcd(p1, q1)  # 780
        self.d = mod_inverse(self.e, self.lambda_n)
        self.m = 65

    def test_n(self):
        self.assertEqual(self.n, 3233)

    def test_lambda_n(self):
        self.assertEqual(self.lambda_n, 780)

    def test_d(self):
        self.assertEqual(self.d, 413)

    def test_encrypt(self):
        c = encrypt(self.m, (self.n, self.e))
        self.assertEqual(c, 2790)

    def test_decrypt(self):
        m = decrypt(2790, (self.n, self.d))
        self.assertEqual(m, 65)

    def test_round_trip(self):
        pub = (self.n, self.e)
        priv = (self.n, self.d)
        c = encrypt(self.m, pub)
        m_back = decrypt(c, priv)
        self.assertEqual(m_back, self.m)

    def test_sign_verify(self):
        priv = (self.n, self.d)
        pub = (self.n, self.e)
        sig = sign(self.m, priv)
        self.assertTrue(verify(self.m, sig, pub))
        # Tampered message should fail
        self.assertFalse(verify(self.m + 1, sig, pub))


class TestEncryptDecryptRoundTrip(unittest.TestCase):
    """Test encrypt/decrypt round-trips with generated keys."""

    @classmethod
    def setUpClass(cls):
        """Generate a 512-bit keypair once for all tests in this class."""
        cls.public_key, cls.private_key = generate_keypair(bits=512)

    def test_small_message(self):
        m = 42
        c = encrypt(m, self.public_key)
        self.assertEqual(decrypt(c, self.private_key), m)

    def test_zero(self):
        m = 0
        c = encrypt(m, self.public_key)
        self.assertEqual(decrypt(c, self.private_key), m)

    def test_one(self):
        m = 1
        c = encrypt(m, self.public_key)
        self.assertEqual(decrypt(c, self.private_key), m)

    def test_large_message(self):
        n = self.public_key[0]
        # Use a message just under n
        m = n - 1
        c = encrypt(m, self.public_key)
        self.assertEqual(decrypt(c, self.private_key), m)

    def test_string_message(self):
        message = "Hello, RSA!"
        m = text_to_int(message)
        c = encrypt(m, self.public_key)
        d = decrypt(c, self.private_key)
        self.assertEqual(int_to_text(d), message)

    def test_message_out_of_range(self):
        n = self.public_key[0]
        with self.assertRaises(ValueError):
            encrypt(n, self.public_key)  # m must be < n
        with self.assertRaises(ValueError):
            encrypt(-1, self.public_key)


class TestSignVerifyRoundTrip(unittest.TestCase):
    """Test sign/verify round-trips with generated keys."""

    @classmethod
    def setUpClass(cls):
        cls.public_key, cls.private_key = generate_keypair(bits=512)

    def test_basic_sign_verify(self):
        m = 12345
        sig = sign(m, self.private_key)
        self.assertTrue(verify(m, sig, self.public_key))

    def test_tampered_message(self):
        m = 12345
        sig = sign(m, self.private_key)
        self.assertFalse(verify(m + 1, sig, self.public_key))

    def test_wrong_signature(self):
        m = 12345
        sig = sign(m, self.private_key)
        self.assertFalse(verify(m, sig + 1, self.public_key))

    def test_string_sign_verify(self):
        message = "Sign this document"
        m = text_to_int(message)
        sig = sign(m, self.private_key)
        self.assertTrue(verify(m, sig, self.public_key))

    def test_message_out_of_range(self):
        n = self.private_key[0]
        with self.assertRaises(ValueError):
            sign(n, self.private_key)


class TestTextConversion(unittest.TestCase):
    """Test text ↔ integer conversion."""

    def test_ascii(self):
        self.assertEqual(int_to_text(text_to_int("abc")), "abc")

    def test_empty(self):
        # text_to_int("") gives 0, and int_to_text(0) gives ""
        self.assertEqual(text_to_int(""), 0)
        self.assertEqual(int_to_text(0), "")

    def test_unicode(self):
        msg = "Hello 🔐 World"
        self.assertEqual(int_to_text(text_to_int(msg)), msg)

    def test_known_value(self):
        # "Hi" → 0x4869 = 18537
        self.assertEqual(text_to_int("Hi"), 0x4869)


class TestGenerateKeypair(unittest.TestCase):
    """Test key generation properties."""

    @classmethod
    def setUpClass(cls):
        cls.public_key, cls.private_key = generate_keypair(bits=512)
        cls.n, cls.e = cls.public_key
        cls.n2, cls.d = cls.private_key

    def test_modulus_matches(self):
        self.assertEqual(self.n, self.n2)

    def test_public_exponent(self):
        self.assertEqual(self.e, 65537)

    def test_modulus_bit_length(self):
        # Should be close to 512 bits (could be 511 or 512)
        self.assertGreaterEqual(self.n.bit_length(), 510)
        self.assertLessEqual(self.n.bit_length(), 512)

    def test_d_is_positive(self):
        self.assertGreater(self.d, 0)


class TestEdgeCases(unittest.TestCase):
    """Additional edge-case tests."""

    def test_power_mod_zero_base(self):
        self.assertEqual(power_mod(0, 100, 7), 0)

    def test_power_mod_one_base(self):
        self.assertEqual(power_mod(1, 999999, 13), 1)

    def test_extended_gcd_both_positive(self):
        g, x, y = extended_gcd(1, 1)
        self.assertEqual(g, 1)
        self.assertEqual(1 * x + 1 * y, 1)

    def test_miller_rabin_two(self):
        self.assertTrue(miller_rabin(2))

    def test_miller_rabin_three(self):
        self.assertTrue(miller_rabin(3))

    def test_encrypt_decrypt_m_equals_zero(self):
        pub, priv = generate_keypair(bits=256)
        c = encrypt(0, pub)
        self.assertEqual(decrypt(c, priv), 0)

    def test_encrypt_decrypt_m_equals_one(self):
        pub, priv = generate_keypair(bits=256)
        c = encrypt(1, pub)
        self.assertEqual(decrypt(c, priv), 1)


if __name__ == "__main__":
    unittest.main()

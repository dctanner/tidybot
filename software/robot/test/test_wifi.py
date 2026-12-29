import unittest

import wifi


class NetworkTests(unittest.TestCase):
    def test_input(self):
        self.assertTrue(wifi.valid_country("GB"))
        for s in ["00", "UK", "gb", "GB;", "GB\n"]:
            self.assertFalse(wifi.valid_country(s))
        wifi.credentials("a network", "test-only", "sae")
        for a in [
            ("", "abcdefgh", "sae"),
            ("x", "123", "wpa-psk"),
            ("s", "aaaaaaaa", "open"),
            ("a" * 33, "abcdefgh", "sae"),
        ]:
            with self.assertRaises(ValueError):
                wifi.credentials(*a)

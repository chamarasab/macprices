import unittest

from prices import parse_idealz, parse_luxuryx, parse_nanotek, parse_thundermac


class PriceParserTests(unittest.TestCase):
    def test_parse_luxuryx_price(self) -> None:
        html = """
        <html><body>
        <h1>MacBook Air 13 inch M5 Chip</h1>
        <p>The MacBook Air 13 inch M5 Chip in Sri Lanka is available at LKR 375,000.00, updated on 2026-06-02.</p>
        <p>Original Price: LKR 386,250</p>
        </body></html>
        """

        result = parse_luxuryx(html)

        self.assertEqual(result.source_name, "LuxuryX")
        self.assertEqual(str(result.current_price), "375000.00")
        self.assertEqual(str(result.original_price), "386250")
        self.assertEqual(result.status, "available")

    def test_parse_luxuryx_original_fallback_from_multiplier(self) -> None:
        html = """
        <html><body>
        <h1>MacBook Air 13 inch M5 Chip</h1>
        <p>The MacBook Air 13 inch M5 Chip in Sri Lanka is available at LKR 375,000.00.</p>
        <p>Original Price: LKR <span x-text="parseInt((state.selected_variant?.price || data.pricing.min_price) * 1.03).toLocaleString('en-US')"></span></p>
        </body></html>
        """

        result = parse_luxuryx(html)

        self.assertEqual(str(result.current_price), "375000.00")
        self.assertEqual(str(result.original_price), "386250")

    def test_parse_thundermac_unavailable(self) -> None:
        html = """
        <html><body>
        <h1>MacBook Air M5 13-inch</h1>
        <p>Special Cash Offer Not Available Original Price Not Available</p>
        </body></html>
        """

        result = parse_thundermac(html)

        self.assertEqual(result.source_name, "ThunderMac")
        self.assertIsNone(result.current_price)
        self.assertEqual(result.status, "unavailable")

    def test_parse_idealz_price(self) -> None:
        html = """
        <html><body>
        <h1>Apple MacBook Air (13.6 inch, M5, 16GB, 512GB, macOS)</h1>
        <p>Original price was: Rs.401,689.00. Current price is: Rs.386,239.00.</p>
        </body></html>
        """

        result = parse_idealz(html)

        self.assertEqual(result.source_name, "iDealz Lanka")
        self.assertEqual(str(result.current_price), "386239.00")
        self.assertEqual(str(result.original_price), "401689.00")
        self.assertEqual(result.status, "available")

    def test_parse_nanotek_price(self) -> None:
        html = """
        <html><body>
        <h1>APPLE MACBOOK AIR M5 13\" 16GB 512GB</h1>
        <p>APPLE MACBOOK AIR M5 13\" 16GB 512GB 399,000 LKR In Stock Add to Cart</p>
        </body></html>
        """

        result = parse_nanotek(html)

        self.assertEqual(result.source_name, "Nanotek")
        self.assertEqual(str(result.current_price), "399000")
        self.assertEqual(result.status, "available")


if __name__ == "__main__":
    unittest.main()
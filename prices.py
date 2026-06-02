from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Optional

import requests
from bs4 import BeautifulSoup


USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)


@dataclass
class ScrapedPrice:
    product_key: str
    product_label: str
    source_name: str
    source_url: str
    product_name: str
    current_price: Optional[Decimal]
    original_price: Optional[Decimal]
    status: str
    summary: str


PRODUCTS = {
    "macbook_air_m5": {
        "label": "MacBook Air M5",
        "eyebrow": "Daily MacBook Air M5 tracker",
        "title": "Compare Sri Lankan MacBook Air M5 prices",
        "description": "Refresh once a day to capture the latest M5 16GB 512GB SSD price from LuxuryX, ThunderMac, iDealz Lanka, and Nanotek.",
        "sources": (
            {
                "name": "LuxuryX",
                "url": "https://luxuryx.lk/macbook-air-m5-price-in-sri-lanka",
                "parser": "parse_luxuryx",
            },
            {
                "name": "ThunderMac",
                "url": "https://thundermac.com/product/253",
                "parser": "parse_thundermac",
            },
            {
                "name": "iDealz Lanka",
                "url": "https://idealz.lk/product/apple-macbook-air-13-6-inch-m5-16gb-512gb-macos/",
                "parser": "parse_idealz",
            },
            {
                "name": "Nanotek",
                "url": "https://www.nanotek.lk/category/apple?type=all&price[]=204000&price[]=799000&attribute[18][]=in%20stock",
                "parser": "parse_nanotek",
            },
        ),
    },
    "iphone_17": {
        "label": "iPhone 17",
        "eyebrow": "Daily iPhone 17 tracker",
        "title": "Compare Sri Lankan iPhone 17 prices",
        "description": "Refresh once a day to capture the latest iPhone 17 price from LuxuryX, Greenware, and ThunderMac.",
        "sources": (
            {
                "name": "LuxuryX",
                "url": "https://luxuryx.lk/apple-iphone-17-price",
                "parser": "parse_luxuryx_iphone_17",
            },
            {
                "name": "Greenware",
                "url": "https://www.greenware.lk/mobile-phones/apple/iphone-17",
                "parser": "parse_greenware_iphone_17",
            },
            {
                "name": "ThunderMac",
                "url": "https://thundermac.com/iphone/iphone-17",
                "parser": "parse_thundermac_iphone_17",
            },
        ),
    },
}


def clean_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    return re.sub(r"\s+", " ", soup.get_text(" ", strip=True))


def fetch_html(url: str) -> str:
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
    response.raise_for_status()
    return response.text


def parse_money(value: str | None) -> Optional[Decimal]:
    if not value:
        return None

    normalized = value.replace(",", "").replace("Rs.", "").replace("Rs", "").replace("LKR", "")
    normalized = normalized.strip()
    if not normalized or normalized.lower() == "not available":
        return None

    try:
        return Decimal(normalized)
    except InvalidOperation:
        return None


def first_match(patterns: list[str], text: str) -> Optional[str]:
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return match.group(1)
    return None


def parse_luxuryx(html: str) -> ScrapedPrice:
    text = clean_text(html)
    title = first_match([r"(MacBook Air 13 inch M5 Chip)"], text) or "MacBook Air 13 inch M5 Chip"
    current = parse_money(
        first_match(
            [
                r"available at\s*LKR\s*([\d,]+(?:\.\d{2})?)",
                r"Starting from\s*LKR\s*([\d,]+(?:\.\d{2})?)",
            ],
            text,
        )
    )
    original = parse_money(
        first_match(
            [
                r"Original Price:\s*LKR\s*([\d,]+(?:\.\d{2})?)",
                r"Original price.*?LKR\s*([\d,]+(?:\.\d{2})?)",
            ],
            text,
        )
    )

    # LuxuryX renders the original price value in the browser using x-text.
    # When raw HTML lacks the numeric value, derive it from current price using the same factor.
    if original is None and current is not None and "* 1.03" in html:
        original = (current * Decimal("1.03")).quantize(Decimal("1"))

    status = "available" if current is not None else "unavailable"
    summary = f"LuxuryX {title} current price {'LKR ' + format(current, ',.2f') if current else 'not found'}"
    return ScrapedPrice(
        product_key="macbook_air_m5",
        product_label="MacBook Air M5",
        source_name="LuxuryX",
        source_url="https://luxuryx.lk/macbook-air-m5-price-in-sri-lanka",
        product_name=title,
        current_price=current,
        original_price=original,
        status=status,
        summary=summary,
    )


def parse_thundermac(html: str) -> ScrapedPrice:
    text = clean_text(html)
    title = first_match([r"(MacBook Air M5 13-inch)", r"(MacBook Air M5 15-inch)"], text) or "MacBook Air M5 13-inch"
    current = parse_money(
        first_match(
            [
                r"Special Cash Offer\s*(Rs\s*[\d,.]+|Not Available)",
                r"Current Price\s*(Rs\s*[\d,.]+|Not Available)",
            ],
            text,
        )
    )
    original = parse_money(
        first_match(
            [
                r"Original Price\s*(Rs\s*[\d,.]+|Not Available)",
            ],
            text,
        )
    )

    if current is None:
        summary = f"ThunderMac {title} price not published on the product page"
        status = "unavailable"
    else:
        summary = f"ThunderMac {title} current price LKR {format(current, ',.2f')}"
        status = "available"

    return ScrapedPrice(
        product_key="macbook_air_m5",
        product_label="MacBook Air M5",
        source_name="ThunderMac",
        source_url="https://thundermac.com/product/253",
        product_name=title,
        current_price=current,
        original_price=original,
        status=status,
        summary=summary,
    )


def parse_idealz(html: str) -> ScrapedPrice:
    text = clean_text(html)
    title = first_match([r"(Apple MacBook Air \(13\.6 inch, M5, 16GB, 512GB, macOS\))"], text) or "Apple MacBook Air (13.6 inch, M5, 16GB, 512GB, macOS)"
    current = parse_money(
        first_match(
            [
                r"Current price is:\s*Rs\.([\d,]+(?:\.\d{2})?)",
                r"Price is:\s*Rs\.([\d,]+(?:\.\d{2})?)",
            ],
            text,
        )
    )
    original = parse_money(
        first_match(
            [
                r"Original price was:\s*Rs\.([\d,]+(?:\.\d{2})?)",
                r"Original price:\s*Rs\.([\d,]+(?:\.\d{2})?)",
            ],
            text,
        )
    )

    status = "available" if current is not None else "unavailable"
    summary = f"iDealz {title} current price {'Rs. ' + format(current, ',.2f') if current else 'not found'}"
    return ScrapedPrice(
        product_key="macbook_air_m5",
        product_label="MacBook Air M5",
        source_name="iDealz Lanka",
        source_url="https://idealz.lk/product/apple-macbook-air-13-6-inch-m5-16gb-512gb-macos/",
        product_name=title,
        current_price=current,
        original_price=original,
        status=status,
        summary=summary,
    )


def parse_nanotek(html: str) -> ScrapedPrice:
    text = clean_text(html)
    title = first_match([r"(APPLE MACBOOK AIR M5 13\" 16GB 512GB)"], text) or "APPLE MACBOOK AIR M5 13\" 16GB 512GB"
    current = parse_money(
        first_match(
            [
                r"APPLE MACBOOK AIR M5 13\" 16GB 512GB.*?(\d[\d,]*)\s*LKR",
                r"(\d[\d,]*)\s*LKR.*?APPLE MACBOOK AIR M5 13\" 16GB 512GB",
            ],
            text,
        )
    )

    status = "available" if current is not None else "unavailable"
    summary = f"Nanotek {title} current price {'LKR ' + format(current, ',.2f') if current else 'not found'}"
    return ScrapedPrice(
        product_key="macbook_air_m5",
        product_label="MacBook Air M5",
        source_name="Nanotek",
        source_url="https://www.nanotek.lk/category/apple?type=all&price[]=204000&price[]=799000&attribute[18][]=in%20stock",
        product_name=title,
        current_price=current,
        original_price=None,
        status=status,
        summary=summary,
    )


def parse_luxuryx_iphone_17(html: str) -> ScrapedPrice:
    text = clean_text(html)
    title = first_match([r"(iPhone 17)"], text) or "iPhone 17"
    current = parse_money(
        first_match(
            [
                r"available at\s*LKR\s*([\d,]+(?:\.\d{2})?)",
                r"Starting from\s*LKR\s*([\d,]+(?:\.\d{2})?)",
            ],
            text,
        )
    )
    original = parse_money(
        first_match(
            [
                r"Original Price:\s*LKR\s*([\d,]+(?:\.\d{2})?)",
                r"Original price.*?LKR\s*([\d,]+(?:\.\d{2})?)",
            ],
            text,
        )
    )
    if original is None and current is not None and "* 1.03" in html:
        original = (current * Decimal("1.03")).quantize(Decimal("1"))

    status = "available" if current is not None else "unavailable"
    summary = f"LuxuryX {title} current price {'LKR ' + format(current, ',.2f') if current else 'not found'}"
    return ScrapedPrice(
        product_key="iphone_17",
        product_label="iPhone 17",
        source_name="LuxuryX",
        source_url="https://luxuryx.lk/apple-iphone-17-price",
        product_name=title,
        current_price=current,
        original_price=original,
        status=status,
        summary=summary,
    )


def parse_greenware_iphone_17(html: str) -> ScrapedPrice:
    text = clean_text(html)
    title = first_match([r"(Apple iPhone 17)"], text) or "Apple iPhone 17"
    current = parse_money(
        first_match(
            [
                r"Apple iPhone 17 quantity\s*1\s*aAdd to basket.*?LKR\.\s*([\d,]+(?:\.\d{2})?)\s+COLOUR",
                r"LKR\.\s*([\d,]+(?:\.\d{2})?)\s+COLOUR\s+SIM",
                r"Apple iPhone 17\s+Add to wishlist.*?LKR\.\s*([\d,]+(?:\.\d{2})?)",
            ],
            text,
        )
    )
    status = "available" if current is not None else "unavailable"
    summary = f"Greenware {title} current price {'LKR ' + format(current, ',.2f') if current else 'not found'}"
    return ScrapedPrice(
        product_key="iphone_17",
        product_label="iPhone 17",
        source_name="Greenware",
        source_url="https://www.greenware.lk/mobile-phones/apple/iphone-17",
        product_name=title,
        current_price=current,
        original_price=None,
        status=status,
        summary=summary,
    )


def parse_thundermac_iphone_17(html: str) -> ScrapedPrice:
    text = clean_text(html)
    title = first_match([r"(iPhone 17)"], text) or "iPhone 17"
    current = parse_money(
        first_match(
            [
                r"iPhone 17\s+iPhone 17\s+Special Cash Offer\s+Rs\s*([\d,]+(?:\.\d{2})?)",
                r"Special Cash Offer\s*Rs\s*([\d,]+(?:\.\d{2})?)",
            ],
            text,
        )
    )
    original = parse_money(
        first_match(
            [
                r"Original Price\s*Rs\s*([\d,]+(?:\.\d{2})?)",
            ],
            text,
        )
    )

    status = "available" if current is not None else "unavailable"
    summary = f"ThunderMac {title} current price {'LKR ' + format(current, ',.2f') if current else 'not found'}"
    return ScrapedPrice(
        product_key="iphone_17",
        product_label="iPhone 17",
        source_name="ThunderMac",
        source_url="https://thundermac.com/iphone/iphone-17",
        product_name=title,
        current_price=current,
        original_price=original,
        status=status,
        summary=summary,
    )


def scrape_source(source_name: str, source_url: str, parser_name: str) -> ScrapedPrice:
    html = fetch_html(source_url)
    parser = globals()[parser_name]
    return parser(html)


def scrape_all_sources() -> list[ScrapedPrice]:
    snapshots: list[ScrapedPrice] = []
    for product_key, product in PRODUCTS.items():
        for source in product["sources"]:
            try:
                snapshots.append(scrape_source(source["name"], source["url"], source["parser"]))
            except Exception as exc:  # noqa: BLE001
                snapshots.append(
                    ScrapedPrice(
                        product_key=product_key,
                        product_label=product["label"],
                        source_name=source["name"],
                        source_url=source["url"],
                        product_name=product["label"],
                        current_price=None,
                        original_price=None,
                        status="error",
                        summary=str(exc),
                    )
                )
    return snapshots
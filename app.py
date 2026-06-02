from __future__ import annotations

import os
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from flask import Flask, flash, redirect, render_template, request, url_for

from db import connect, fetch_latest_rows, fetch_recent_rows, save_snapshots
from prices import PRODUCTS, scrape_all_sources


app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "mac-prices-local-secret")


def colombo_today() -> date:
    return datetime.now(ZoneInfo("Asia/Colombo")).date()


def format_money(value: Decimal | None) -> str:
    if value is None:
        return "Not available"
    return f"LKR {value:,.2f}"


@app.template_filter("money")
def money_filter(value: Decimal | None) -> str:
    return format_money(value)


@app.template_filter("titlecase")
def titlecase_filter(value: str) -> str:
    return value.replace("_", " ").title()


def get_active_product_key() -> str:
    product_key = request.args.get("tab", "macbook_air_m5")
    return product_key if product_key in PRODUCTS else "macbook_air_m5"


def load_dashboard(product_key: str) -> tuple[list[dict], list[dict], dict[str, object], dict[str, str]]:
    with connect() as connection:
        latest_rows = fetch_latest_rows(connection, product_key)
        recent_rows = fetch_recent_rows(connection, product_key)

    today = colombo_today()
    today_rows = [row for row in latest_rows if row["snapshot_date"] == today]
    rows = today_rows or latest_rows

    prices = [row["current_price"] for row in rows if row["current_price"] is not None]
    stats = {
        "today": today,
        "tracked_sources": len(rows),
        "available_prices": len(prices),
        "lowest": min(prices) if prices else None,
        "highest": max(prices) if prices else None,
    }
    return rows, recent_rows, stats, PRODUCTS[product_key]


@app.get("/")
def index():
    active_product_key = get_active_product_key()
    try:
        rows, recent_rows, stats, product = load_dashboard(active_product_key)
        error = None
    except Exception as exc:  # noqa: BLE001
        rows, recent_rows, stats, product = [], [], {"today": colombo_today(), "tracked_sources": 0, "available_prices": 0, "lowest": None, "highest": None}, PRODUCTS[active_product_key]
        error = str(exc)
    return render_template(
        "index.html",
        rows=rows,
        recent_rows=recent_rows,
        stats=stats,
        product=product,
        products=PRODUCTS,
        active_product_key=active_product_key,
        error=error,
    )


@app.post("/refresh")
def refresh_prices():
    snapshot_date = colombo_today()
    active_product_key = get_active_product_key()
    snapshots = scrape_all_sources()

    with connect() as connection:
        save_snapshots(connection, snapshot_date, snapshots)

    available = sum(1 for snapshot in snapshots if snapshot.status == "available")
    flash(f"Updated {len(snapshots)} sources. Live prices found for {available} of them.", "success")
    if available == 0:
        flash("No live prices were exposed by the target pages. The rows were still stored for today.", "warning")
    return redirect(url_for("index", tab=active_product_key))


if __name__ == "__main__":
    app.run(debug=True)
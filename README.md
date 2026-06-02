# Mac Prices Sri Lanka

This project tracks the MacBook Air M5 16GB / 512GB SSD price from:

- LuxuryX
- ThunderMac
- iDealz Lanka
- Nanotek

It stores one snapshot per source per day in MySQL and exposes a simple webpage with a `Refresh Prices` button.

## Setup

1. Create a MySQL database.
2. Copy `.env.example` to `.env` and fill in the MySQL settings.
3. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

4. Run the app:

```bash
flask --app app run
```

## Database

The app creates this table automatically if it does not already exist:

- `macbook_air_m5_prices`

Each row is unique for a given `snapshot_date` and `source_name`.

## Notes

- LuxuryX and iDealz currently expose direct price text for the target configuration.
- Nanotek exposes the target M5 13-inch 16GB 512GB price on its Apple category listing.
- ThunderMac appears to list the product but not publish a live price for the exact variant, so the app stores that as `unavailable` when the page does not expose a number.
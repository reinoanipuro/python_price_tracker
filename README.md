# Price Tracker

A small Python project that scrapes product prices from multiple stores, stores them in `prices.csv`, creates charts, and sends a Telegram notification when a price drops.

## Features
- Scrapes stores using `requests` + BeautifulSoup and Playwright fallback for JS-heavy sites
- Persists price history to `prices.csv` (date format: DD-MM-YYYY)
- Generates charts (`latest_prices.png`, `latest_prices_timeseries.png`) with `pandas` + `matplotlib`
- Sends Telegram notifications on price drops (uses `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`)
- Scheduled GitHub Actions workflow to run daily and commit artifacts

## Quick start (local)
1. Create a virtual environment and install dependencies:
   ```powershell
   python -m venv .venv
   . .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python -m playwright install
   ```

2. Set Telegram env vars in the same terminal session:
   ```powershell
   $env:TELEGRAM_BOT_TOKEN = 'your_bot_token'
   $env:TELEGRAM_CHAT_ID = 'your_chat_id'
   ```

3. Run the scraper:
   ```powershell
   python price_scraping.py
   ```

## GitHub Actions
The repository includes `.github/workflows/scrape.yml` which runs daily and on manual dispatch. Add the following repository secrets (Repository > Settings > Secrets):
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

You can add them using the GitHub CLI:
```bash
gh secret set TELEGRAM_BOT_TOKEN -b"your_bot_token"
gh secret set TELEGRAM_CHAT_ID -b"your_chat_id"
```

## Tests
Run unit tests with `pytest`:
```powershell
pytest -q
```

## License
MIT — see `LICENSE` file.

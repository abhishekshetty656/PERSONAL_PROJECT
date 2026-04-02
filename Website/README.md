# IPL Last Digit Prediction Game

A Python-based full-stack IPL prediction app for choosing the last digit of the first innings score.

## Features

- User registration and login with Flask sessions
- Wallet balance management and secure betting
- Admin match creation, result entry, and payout processing
- Maximum 3 digit selections per user per match
- Prize crediting for winners and transaction logging
- Responsive UI with Flask templates and CSS
- SQLite backend for zero-install database support

## Folder structure

- `python-backend/` — Flask app, SQLite database support, HTML templates, and static CSS
- `backend/` — original Node.js scaffold (not required for Python setup)
- `frontend/` — original React scaffold (not required for Python setup)

## Setup

### Python backend

1. Install dependencies:
   ```bash
   python -m pip install -r python-backend/requirements.txt
   ```
2. Run the Flask app:
   ```bash
   python python-backend/app.py
   ```
3. Open the app in your browser at:
   ```bash
   http://localhost:8000
   ```

### Admin access

A sample admin user is created automatically when the Python backend starts:

- Email: `admin@iplgame.com`
- Password: `Admin@123`

## How it works

- Users pick between 1 and 3 digits (0–9) for the active match
- Each selected digit costs ₹10 and deducts from the wallet
- When the admin publishes the match result, winners receive the configured prize amount
- Bets, transactions, and results are stored in SQLite

## Notes

- New users start with a wallet balance of ₹100
- The sample match is seeded at startup: `IPL Match 1 – First Innings`
- The Python app does not require Node.js to run

## Run commands

- Start the app: `python python-backend/app.py`
- Visit: `http://localhost:8000`

Enjoy the Python version of the IPL last-digit game. If you want, I can also simplify the UI further or add a deployment-ready `gunicorn` configuration.

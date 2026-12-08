# AONE Refrigeration

Punjabi-first customer booking website and Telegram service bot for AONE Refrigeration, Mohla Pndori, Sultanpur Lodhi, Punjab.

## Included
- Responsive customer website with service request form and complaint tracking
- Flask API with SQLite storage
- Telegram bot for new booking alerts and admin status updates (starter)
- Cash / UPI payment method recording (not automatic payment verification)

## Business settings
- Service area: 25 km from Mohla Pndori (GPS radius validation is not enabled until exact shop coordinates are configured)
- Services: AC repair, fridge repair, commercial AC, installation
- Payment: Cash and UPI
- Technician slots: 3

## Run locally
1. Copy `.env.example` to `.env` and fill in secrets.
2. Install: `pip install -r requirements.txt`
3. Start API: `python app.py`
4. Open `http://127.0.0.1:5000`

Do not commit your real Telegram bot token or admin secrets. This starter is not yet deployed or production-hardened.
## Private partner admin
- Open `/admin` after hosting to use the private partner dashboard.
- Set a strong `ADMIN_PASSWORD` and a long random `FLASK_SECRET_KEY` in the hosting provider's environment/secrets settings before making the site public.
- The customer website does not expose partner income, expenses, bike trips, or settlements. Those are only available after admin login.
- Partner records currently use the labels `Partner 1` and `Partner 2`; change these labels in the admin interface/code when the partners' display names are decided.
- Profit share defaults to 50/50. Set `PARTNER_1_SHARE` to another percentage if the agreed split differs; Partner 2 receives the remainder.
- Work-bike fuel defaults: petrol ₹106/L, mileage 50 km/L (₹2.12/km). Configure `PETROL_PRICE` and `BIKE_MILEAGE` if they change.
- Start GPS trip tracking only for business journeys. Keep the admin page open during the trip; browser GPS sampling can pause when the phone sleeps or the page is closed, so recorded distance may be incomplete. Confirm fuel entries before using them for final accounts.
- Each income entry is credited to the partner who received it; each expense entry is assigned to the partner who personally paid it. This is needed for correct settlement calculations.
- SQLite is suitable for initial testing only. For reliable multi-user live use, configure persistent database storage/backups and HTTPS on the hosting provider.

## Partner access and correcting mistakes
- The private admin login now asks which partner is signing in: Sukhchain Singh or Hardev Singh.
- Set two different strong secrets in Render Environment: `SUKHCHAIN_PASSWORD` and `HARDEV_PASSWORD`. Do not use the old shared `ADMIN_PASSWORD` for these new logins.
- Both partners can see the shared business totals, receipts, expenses, settlement, complaints and entries.
- A mistaken ledger entry can be deleted from Recent Transactions after a confirmation prompt. Completed trip records can also be deleted after confirmation.
- The customer booking and complaint-tracking website is the public home page at `/`; partner accounting remains behind `/admin`.
- No native Android app has been built yet; the mobile-friendly customer website can be opened from a phone browser and added to the home screen.

## Telegram bot shared API setup
- The Telegram bot now reads and updates complaints through the same deployed Flask API used by the customer website; it no longer reads a separate local SQLite file.
- Set `BOT_API_SECRET` in Render Environment and add the exact same value as a GitHub Actions repository secret named `BOT_API_SECRET`.
- Add GitHub Actions secret `AONE_API_URL` with value `https://aone-refrigeration.onrender.com`.
- Keep `TELEGRAM_BOT_TOKEN` and `TELEGRAM_ADMIN_CHAT_ID` as GitHub Actions secrets. For two partner Telegram accounts, set `TELEGRAM_ADMIN_CHAT_IDS` to their numeric chat IDs separated by a comma.
- Run the GitHub Actions workflow manually to start polling. GitHub-hosted runs are time-limited; this is not yet a permanent 24/7 bot host.

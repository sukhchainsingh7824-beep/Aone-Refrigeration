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
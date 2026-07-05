"""
Central configuration. Everything sensitive is read from environment variables
so nothing secret is ever committed to GitHub.

For local development, values are read from a `.env` file (see .env.example).
On Render, you set these in the dashboard under Environment.
"""
import os
from dotenv import load_dotenv

load_dotenv()  # loads .env when running locally; harmless on Render


class Config:
    # --- Core Flask ---
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-change-me")

    # --- Database ---
    # Render / Neon give you a URL starting with "postgres://".
    # SQLAlchemy needs "postgresql://", so we patch it.
    _db_url = os.environ.get("DATABASE_URL", "sqlite:///litensity.db")
    if _db_url.startswith("postgres://"):
        _db_url = _db_url.replace("postgres://", "postgresql://", 1)
    SQLALCHEMY_DATABASE_URI = _db_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- Admin panel login ---
    ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "changeme123")

    # --- Google Cloud Storage (images + decks) ---
    # If GCS_BUCKET is not set, the app falls back to saving files locally
    # in static/uploads (fine for testing, but files vanish on Render redeploys).
    GCS_BUCKET = os.environ.get("GCS_BUCKET")
    # The service-account JSON. On Render you paste the whole JSON into this var.
    GCS_CREDENTIALS_JSON = os.environ.get("GCS_CREDENTIALS_JSON")

    # --- Email (Gmail SMTP) ---
    SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_USER = os.environ.get("SMTP_USER")          # your gmail address
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD")  # 16-char Gmail app password
    FROM_NAME = os.environ.get("FROM_NAME", "Litensity Foods & Beverages")

    # Max upload size (25 MB) — keeps a bad upload from crashing the app.
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024

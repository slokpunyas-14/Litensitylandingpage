# Litensity Foods & Beverages — Website

A clean, white, responsive marketing site for Litensity with a built-in admin
panel. Visitors browse the brands (BIGGUYS, DCube) and founders, then request a
brand deck by leaving their name/email/phone — the deck is emailed automatically
and the lead is saved.

**Stack:** Flask (Python) · PostgreSQL · Google Cloud Storage (images + decks) ·
Gmail SMTP (sending) · Render (hosting) · GitHub (code).

---

## What you can manage from `/admin`
- **Page text** — hero, About Litensity, founders intro, **and all contact details** (address, phone, email, social links, company name).
- **Brands** — name, tagline, description, **store image**, and the **deck file** that gets emailed.
- **Founders** — add/edit/delete cards with **photo**, **bio**, and **LinkedIn button**.
- **Leads** — every deck request, with one-click **CSV export**.

## Real data already pre-filled (from litensity.com)
On first run the site comes seeded with your live details, so it's not empty:
- **Contact** — L-148, 5th Main Rd, Sector 6, HSR Layout, Bangalore South, KA 560102 · +91-8187311520 · reachus@litensity.com
- **Founders** — Naveen Babu Gorantla (Founder & CEO), Niranjan Babu Bandla (Founder & COO), Raj Kumar Vinnakota (Founder, CFO & CTO). *Bios and LinkedIn links are blank — add them in the admin panel. You can reuse the founder photos from your current site if you like.*
- **Contact section** includes a live Google Map (no API key needed) and social buttons that appear once you paste in the URLs.

> Note: your live corporate site is branded **"Litensity Services Pvt. Ltd."** and lists Belgian Waffle Co., Beamer Brands, and Bigguys. This new site follows your brief — **Litensity Foods & Beverages** with **BIGGUYS + DCube**. Change the company name anytime under Admin → Page text, and the brands under Admin → Brands.

---

## A. Run it on your laptop first (recommended)

1. Install Python 3.11+.
2. In this folder:
   ```bash
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and fill in at least `SECRET_KEY`,
   `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `SMTP_USER`, `SMTP_PASSWORD`.
   (Leave `DATABASE_URL` and `GCS_BUCKET` blank — it uses SQLite + local file
   storage for testing.)
4. Run:
   ```bash
   python app.py
   ```
5. Open `http://localhost:5000` (site) and `http://localhost:5000/admin` (admin).

---

## B. Gmail app password (for sending decks)
1. The Gmail account needs **2-Step Verification ON**.
2. Go to Google Account → Security → **App passwords**.
3. Create one (name it "Litensity site"). Copy the 16-character code.
4. Put your Gmail address in `SMTP_USER` and the 16-char code in `SMTP_PASSWORD`.

> Gmail sends fine for low volume. If you grow to hundreds of emails/day, switch
> to a service like Resend or SendGrid (only `emailer.py` changes).

---

## C. Google Cloud Storage (images + decks that survive deploys)
Render's free disk is wiped on every deploy, so uploads must live in GCS.

1. Go to <https://console.cloud.google.com> → create a project (e.g. `litensity`).
2. Search **Cloud Storage** → **Create bucket** (e.g. `litensity-website-media`).
   - Location: `asia-south1` (Mumbai).
   - Uncheck "Enforce public access prevention".
   - Access control: **Uniform**.
3. After creating, open the bucket → **Permissions** → **Grant access**:
   - New principal: `allUsers`
   - Role: **Storage Object Viewer** → Save. (This makes uploaded images viewable on the site.)
4. Create a **service account**: IAM & Admin → Service Accounts → Create.
   - Give it the **Storage Object Admin** role.
   - Open it → **Keys** → Add key → **JSON** → download the file.
5. Open that JSON file, copy the **entire contents onto one line**, and use it as
   the value of `GCS_CREDENTIALS_JSON`. Set `GCS_BUCKET` to your bucket name.

---

## D. Database (persistent)
Pick one:
- **Neon** (free, doesn't expire): <https://neon.tech> → create project → copy the
  connection string into `DATABASE_URL`.
- **Render PostgreSQL**: create it inside Render (Section E) and copy its
  **Internal Database URL** into `DATABASE_URL`.

The app creates all tables automatically on first boot.

---

## E. Deploy: GitHub → Render
1. Create a **GitHub** repo and push this folder:
   ```bash
   git init
   git add .
   git commit -m "Litensity website"
   git branch -M main
   git remote add origin https://github.com/<you>/litensity-website.git
   git push -u origin main
   ```
2. On <https://render.com> → **New → Web Service** → connect the repo.
3. Settings:
   - Runtime: **Python**
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`
4. **Environment** tab → add every key from your `.env`
   (`SECRET_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `DATABASE_URL`,
   `GCS_BUCKET`, `GCS_CREDENTIALS_JSON`, `SMTP_USER`, `SMTP_PASSWORD`, `FROM_NAME`).
5. **Create Web Service.** When it's live, open the URL, go to `/admin`, log in,
   and add your store images, decks, and founders.

That's it. Custom domain: Render → Settings → **Custom Domains**.

---

## Quick file map
| File | What it does |
|------|--------------|
| `app.py` | All routes (public site + admin) |
| `models.py` | Database tables + starter content |
| `storage.py` | Uploads to GCS (or local while testing) |
| `emailer.py` | Sends the deck via Gmail |
| `config.py` | Reads settings from environment |
| `templates/` | Public pages + admin pages |
| `static/css/style.css` | The white, responsive theme |

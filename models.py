"""
Database models. Four tables:

- Content : editable text snippets (about-us copy, hero text, etc.) as key/value
- Brand   : the two brands (BIGGUYS, DCube) — description, store image, deck file
- Founder : founder cards — photo, bio, LinkedIn link
- Lead    : captured name / email / phone whenever someone requests a deck
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Content(db.Model):
    """Simple key/value store for editable page text."""
    __tablename__ = "content"
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(80), unique=True, nullable=False)
    value = db.Column(db.Text, default="")

    @staticmethod
    def get(key, default=""):
        row = Content.query.filter_by(key=key).first()
        return row.value if row and row.value else default

    @staticmethod
    def set(key, value):
        row = Content.query.filter_by(key=key).first()
        if not row:
            row = Content(key=key)
            db.session.add(row)
        row.value = value
        db.session.commit()


class Brand(db.Model):
    __tablename__ = "brand"
    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(40), unique=True, nullable=False)  # "biguys" / "dcube"
    name = db.Column(db.String(120), nullable=False)
    tagline = db.Column(db.String(200), default="")
    description = db.Column(db.Text, default="")
    store_image_url = db.Column(db.String(500), default="")
    deck_url = db.Column(db.String(500), default="")       # link to the file in storage
    deck_filename = db.Column(db.String(200), default="")  # original name for the email
    sort_order = db.Column(db.Integer, default=0)


class Founder(db.Model):
    __tablename__ = "founder"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    title = db.Column(db.String(120), default="")
    bio = db.Column(db.Text, default="")
    image_url = db.Column(db.String(500), default="")
    linkedin_url = db.Column(db.String(500), default="")
    sort_order = db.Column(db.Integer, default=0)


class Lead(db.Model):
    __tablename__ = "lead"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(40), nullable=False)
    brand_requested = db.Column(db.String(120), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


def seed_defaults():
    """Create the two brands and starter copy on first run, if empty."""
    if Brand.query.count() == 0:
        db.session.add_all([
            Brand(
                slug="biguys",
                name="BIGGUYS",
                tagline="Korean-Indian fusion fried chicken, born in Bangalore.",
                description=(
                    "As master franchise partner for Andhra Pradesh, Litensity brings "
                    "BIGGUYS' bold, crunchy, flavour-forward fried chicken to a new market. "
                    "A youthful QSR brand built for craveability, speed, and repeat visits."
                ),
                sort_order=1,
            ),
            Brand(
                slug="dcube",
                name="DCube Desserts Cafe",
                tagline="Waffles, croffles, cheesecakes & more — crafted daily.",
                description=(
                    "DCube is Litensity's own dessert-cafe brand: waffles, donuts, croffles, "
                    "croissants, cheesecakes, tres leches and brownies made to bring people "
                    "back for the next sweet moment."
                ),
                sort_order=2,
            ),
        ])
        db.session.commit()

    # starter editable copy
    defaults = {
        "hero_title": "Litensity Foods & Beverages",
        "hero_subtitle": "A house of food & beverage brands built for taste, scale, and loyalty.",
        "about_title": "About Litensity",
        "about_body": (
            "Litensity Foods & Beverages Private Limited is a food & beverage holding "
            "company. We hold the master franchise rights for BIGGUYS in Andhra Pradesh "
            "and operate our own dessert-cafe brand, DCube. Our focus is simple: build "
            "brands people crave, run them with operational discipline, and grow them "
            "sustainably across markets."
        ),
        "founders_title": "The Founders",
        "founders_intro": "The people building Litensity.",
        # --- company + contact (pulled from litensity.com) ---
        "company_legal_name": "Litensity Foods & Beverages Private Limited",
        "contact_title": "Get in touch",
        "contact_intro": "Questions, partnerships, or franchise enquiries — we'd love to hear from you.",
        "contact_address": "L-148, 5th Main Rd, Sector 6, HSR Layout, Bangalore South, Bangalore, KA 560102, India",
        "contact_phone": "+91-8187311520",
        "contact_email": "reachus@litensity.com",
        "contact_facebook": "",
        "contact_instagram": "",
        "contact_linkedin": "",
        "contact_whatsapp": "",
    }
    for k, v in defaults.items():
        if not Content.query.filter_by(key=k).first():
            db.session.add(Content(key=k, value=v))
    db.session.commit()

    # starter founders (real leadership from litensity.com) — bios & LinkedIn
    # links are left blank for you to fill in via the admin panel.
    if Founder.query.count() == 0:
        db.session.add_all([
            Founder(name="Naveen Babu Gorantla", title="Founder & CEO", sort_order=1),
            Founder(name="Niranjan Babu Bandla", title="Founder & COO", sort_order=2),
            Founder(name="Raj Kumar Vinnakota", title="Founder, CFO & CTO", sort_order=3),
        ])
        db.session.commit()

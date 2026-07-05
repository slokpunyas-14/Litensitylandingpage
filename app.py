"""
Litensity Foods & Beverages — website + admin panel.

Public site:
  /                     landing page (about, brands, founders, deck CTAs)
  /deck/<slug>          lead-capture form for a brand's deck
  /deck/<slug>/submit   handles the form, saves the lead, emails the deck
  /thank-you            confirmation page

Admin panel (password protected):
  /admin/login          log in
  /admin                dashboard
  /admin/content        edit About / hero / founders intro text
  /admin/brands         edit brand copy, store image, deck file
  /admin/founders       add / edit / delete founders
  /admin/leads          view + export captured leads
"""
import csv
import io
import functools

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, Response, abort,
)

from config import Config
from models import db, seed_defaults, Content, Brand, Founder, Lead
import storage
from emailer import send_deck_email


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)

    with app.app_context():
        db.create_all()
        seed_defaults()

    register_routes(app)
    return app


# ---------- auth helper ----------
def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin_login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def register_routes(app):

    @app.context_processor
    def inject_site():
        """Make company + contact details available to every template."""
        keys = ["company_legal_name", "contact_title", "contact_intro",
                "contact_address", "contact_phone", "contact_email",
                "contact_facebook", "contact_instagram", "contact_linkedin",
                "contact_whatsapp"]
        from datetime import datetime
        return {"site": {k: Content.get(k) for k in keys},
                "current_year": datetime.utcnow().year}

    # ===================== PUBLIC =====================
    @app.route("/")
    def home():
        brands = Brand.query.order_by(Brand.sort_order).all()
        founders = Founder.query.order_by(Founder.sort_order).all()
        content = {c.key: c.value for c in Content.query.all()}
        return render_template("index.html", brands=brands,
                               founders=founders, c=content)

    @app.route("/deck/<slug>")
    def deck_request(slug):
        brand = Brand.query.filter_by(slug=slug).first_or_404()
        return render_template("deck_request.html", brand=brand)

    @app.route("/deck/<slug>/submit", methods=["POST"])
    def deck_submit(slug):
        brand = Brand.query.filter_by(slug=slug).first_or_404()
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip()
        phone = (request.form.get("phone") or "").strip()

        if not (name and email and phone):
            flash("Please fill in your name, email and phone number.", "error")
            return redirect(url_for("deck_request", slug=slug))

        # save the lead first — never lose it, even if the email fails
        lead = Lead(name=name, email=email, phone=phone,
                    brand_requested=brand.name)
        db.session.add(lead)
        db.session.commit()

        ok, msg = send_deck_email(email, name, brand)
        if not ok:
            flash(msg, "error")
            return redirect(url_for("deck_request", slug=slug))

        return redirect(url_for("thank_you", brand=brand.name))

    @app.route("/thank-you")
    def thank_you():
        return render_template("thank_you.html", brand=request.args.get("brand", ""))

    # ===================== ADMIN =====================
    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        if request.method == "POST":
            u = request.form.get("username")
            p = request.form.get("password")
            if u == app.config["ADMIN_USERNAME"] and p == app.config["ADMIN_PASSWORD"]:
                session["is_admin"] = True
                return redirect(request.args.get("next") or url_for("admin_dashboard"))
            flash("Wrong username or password.", "error")
        return render_template("admin/login.html")

    @app.route("/admin/logout")
    def admin_logout():
        session.clear()
        return redirect(url_for("admin_login"))

    @app.route("/admin")
    @login_required
    def admin_dashboard():
        stats = {
            "leads": Lead.query.count(),
            "founders": Founder.query.count(),
            "brands": Brand.query.count(),
        }
        recent = Lead.query.order_by(Lead.created_at.desc()).limit(5).all()
        return render_template("admin/dashboard.html", stats=stats, recent=recent)

    # ---- editable text ----
    @app.route("/admin/content", methods=["GET", "POST"])
    @login_required
    def admin_content():
        keys = ["hero_title", "hero_subtitle", "about_title", "about_body",
                "founders_title", "founders_intro",
                "company_legal_name", "contact_title", "contact_intro",
                "contact_address", "contact_phone", "contact_email",
                "contact_facebook", "contact_instagram", "contact_linkedin",
                "contact_whatsapp"]
        if request.method == "POST":
            for k in keys:
                Content.set(k, request.form.get(k, ""))
            flash("Content saved.", "success")
            return redirect(url_for("admin_content"))
        content = {k: Content.get(k) for k in keys}
        return render_template("admin/content.html", content=content)

    # ---- brands (store image + deck) ----
    @app.route("/admin/brands", methods=["GET", "POST"])
    @login_required
    def admin_brands():
        brands = Brand.query.order_by(Brand.sort_order).all()
        if request.method == "POST":
            brand = Brand.query.get_or_404(int(request.form["brand_id"]))
            brand.name = request.form.get("name", brand.name)
            brand.tagline = request.form.get("tagline", brand.tagline)
            brand.description = request.form.get("description", brand.description)

            img = request.files.get("store_image")
            if img and img.filename:
                url, _ = storage.save_file(img, folder="stores")
                brand.store_image_url = url

            deck = request.files.get("deck")
            if deck and deck.filename:
                url, original = storage.save_file(deck, folder="decks")
                brand.deck_url = url
                brand.deck_filename = original

            db.session.commit()
            flash(f"{brand.name} updated.", "success")
            return redirect(url_for("admin_brands"))
        return render_template("admin/brands.html", brands=brands)

    # ---- founders (CRUD) ----
    @app.route("/admin/founders", methods=["GET", "POST"])
    @login_required
    def admin_founders():
        if request.method == "POST":
            action = request.form.get("action")

            if action == "delete":
                f = Founder.query.get_or_404(int(request.form["founder_id"]))
                db.session.delete(f)
                db.session.commit()
                flash("Founder removed.", "success")
                return redirect(url_for("admin_founders"))

            # add or update
            fid = request.form.get("founder_id")
            f = Founder.query.get(int(fid)) if fid else Founder()
            f.name = request.form.get("name", "").strip()
            f.title = request.form.get("title", "").strip()
            f.bio = request.form.get("bio", "").strip()
            f.linkedin_url = request.form.get("linkedin_url", "").strip()
            f.sort_order = int(request.form.get("sort_order") or 0)

            img = request.files.get("image")
            if img and img.filename:
                url, _ = storage.save_file(img, folder="founders")
                f.image_url = url

            if not fid:
                db.session.add(f)
            db.session.commit()
            flash("Founder saved.", "success")
            return redirect(url_for("admin_founders"))

        founders = Founder.query.order_by(Founder.sort_order).all()
        return render_template("admin/founders.html", founders=founders)

    # ---- leads ----
    @app.route("/admin/leads")
    @login_required
    def admin_leads():
        leads = Lead.query.order_by(Lead.created_at.desc()).all()
        return render_template("admin/leads.html", leads=leads)

    @app.route("/admin/leads.csv")
    @login_required
    def admin_leads_csv():
        out = io.StringIO()
        w = csv.writer(out)
        w.writerow(["Name", "Email", "Phone", "Brand requested", "Date (UTC)"])
        for l in Lead.query.order_by(Lead.created_at.desc()).all():
            w.writerow([l.name, l.email, l.phone, l.brand_requested,
                        l.created_at.strftime("%Y-%m-%d %H:%M")])
        return Response(
            out.getvalue(), mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=leads.csv"},
        )

    # small health check for Render
    @app.route("/healthz")
    def healthz():
        return "ok", 200


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)

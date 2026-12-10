import os
from flask import Flask, flash, redirect, render_template, request, url_for
from admin import init_admin
from config import Config
from models import (
    FINISHING_OPTIONS,
    PAYMENT_TYPES,
    PROPERTY_TYPES,
    Lead,
    Property,
    db,
    DELIVERY_STATUS_OPTIONS,

)


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    init_admin(app)

    with app.app_context():
        db.create_all()

    @app.route("/", methods=["GET"])
    def home():
        selected_type = request.args.get("type", "").strip()
        selected_finishing = request.args.get("finishing", "").strip()
        selected_payment = request.args.get("payment_type", "").strip()
        location_query = request.args.get("location", "").strip()
        locations_rows = db.session.query(Property.location).distinct().order_by(Property.location.asc()).all()
        locations_list = [row[0] for row in locations_rows if row[0]]
        min_price = request.args.get("min_price", "").strip()
        max_price = request.args.get("max_price", "").strip()
        offer_type = request.args.get("offer_type", "").strip().lower()
        query = Property.query
        selected_delivery = request.args.get("delivery_status", "").strip()
        sort_by = request.args.get("sort_by", "newest").strip()

    

        if selected_type:
            query = query.filter(Property.property_type == selected_type)

        if selected_finishing:
            query = query.filter(Property.finishing == selected_finishing)

        if selected_payment:
            query = query.filter(Property.payment_type == selected_payment)

        if location_query:
            query = query.filter(Property.location == location_query)

        if selected_delivery:
            query = query.filter(Property.delivery_status == selected_delivery)

        if min_price:
            try:
                query = query.filter(Property.price >= float(min_price))
            except ValueError:
                pass

        if max_price:
            try:
                query = query.filter(Property.price <= float(max_price))
            except ValueError:
                pass

        if offer_type in ("sale", "rent"):
            query = query.filter(Property.offer_type == offer_type)

        if sort_by == "price_asc":
            properties = query.order_by(Property.price.asc(), Property.created_at.desc()).all()
        elif sort_by == "price_desc":
            properties = query.order_by(Property.price.desc(), Property.created_at.desc()).all()
        else:  # newest (الافتراضي: المميز أولاً ثم الأحدث)
            properties = query.order_by(Property.is_featured.desc(), Property.created_at.desc()).all()

        return render_template(
            "index.html",
            properties=properties,
            property_types=[t[0] for t in PROPERTY_TYPES],
            finishing_options=[f[0] for f in FINISHING_OPTIONS],
            payment_types=[p[0] for p in PAYMENT_TYPES],
            delivery_options=[d[0] for d in DELIVERY_STATUS_OPTIONS],
            locations_list=locations_list,
            selected_type=selected_type,
            selected_finishing=selected_finishing,
            selected_payment=selected_payment,
            selected_delivery=selected_delivery,
            location_query=location_query,
            min_price=min_price,
            max_price=max_price,
            offer_type=offer_type,
            sort_by=sort_by,
        )

    @app.route("/property/<int:property_id>", methods=["GET", "POST"])
    def property_detail(property_id):
        prop = Property.query.get_or_404(property_id)

        if request.method == "POST":
            client_name = request.form.get("client_name", "").strip()
            phone = request.form.get("phone", "").strip()
            budget_note = request.form.get("budget_note", "").strip()
            notes = request.form.get("notes", "").strip()

            if not client_name or not phone:
                flash("Please enter your name and phone number.", "error")
                return redirect(url_for("property_detail", property_id=prop.id))

            new_lead = Lead(
                property_id=prop.id,
                client_name=client_name,
                phone=phone,
                budget_note=budget_note,
                notes=notes,
                status="New",
            )
            db.session.add(new_lead)
            db.session.commit()

            flash("Thank you! Your inquiry has been received. Our team will contact you soon.", "success")
            return redirect(url_for("property_detail", property_id=prop.id))

        return render_template("property_detail.html", prop=prop)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
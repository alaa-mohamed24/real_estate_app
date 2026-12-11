from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

PROPERTY_TYPES = [
    ("Apartment", "Apartment"),
    ("Villa", "Villa"),
    ("Duplex", "Duplex"),
    ("Roof", "Roof"),
    ("Penthouse", "Penthouse"),
    ("Basement", "Basement"),
    ("Building", "Building"),
    ("Shop", "Shop"),
    ("Chalet", "Chalet"),
    ("Land", "Land"),
    ("Mall", "Mall"),
    ("University", "University"),
    ("School", "School"),
    ("Hospital", "Hospital"),
    ("Clinic", "Clinic"),
    ("Pharmacy", "Pharmacy"),
    
    
]

FINISHING_OPTIONS = [
    ("Core & Shell", "Core & Shell"),
    ("Semi-Finished", "Semi-Finished"),
    ("Super Lux", "Super Lux"),
]

PAYMENT_TYPES = [
    ("Cash", "Cash"),
    ("Installments", "Installments"),
    ("Cash & Installments", "Cash & Installments"),
]
DELIVERY_STATUS_OPTIONS = [
    ("Ready to Move", "Ready to Move"),
    ("Off-Plan", "Off-Plan"),
]


class Property(db.Model):
    __tablename__ = "properties"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)

    property_type = db.Column(db.String(50), nullable=False, index=True)
    finishing = db.Column(db.String(50), nullable=False, index=True)
    payment_type = db.Column(db.String(50), default="Cash & Installments")

    price = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(10), default="EGP")
    area_sqm = db.Column(db.Float, nullable=False)
    location = db.Column(db.String(150), nullable=False, index=True)

    is_featured = db.Column(db.Boolean, default=False)
    is_sold = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    offer_type = db.Column(db.String(20), nullable=False, default="sale")  # "sale" أو "rent"

    delivery_status = db.Column(db.String(50), nullable=False, default="Ready to Move", index=True)

    # علاقات الجداول
    images = db.relationship(
        "PropertyImage",
        backref="property",
        lazy=True,
        cascade="all, delete-orphan",
    )
    leads = db.relationship(
        "Lead",
        backref="property",
        lazy=True,
    )

    def __str__(self):
        return f"{self.title} ({self.property_type})"


class PropertyImage(db.Model):
    __tablename__ = "property_images"

    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey("properties.id"), nullable=False)
    image_filename = db.Column(db.String(255), nullable=False)
    is_main = db.Column(db.Boolean, default=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __str__(self):
        return f"Image #{self.id} - {self.image_filename}"


class Lead(db.Model):
    __tablename__ = "leads"

    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey("properties.id"), nullable=True)

    client_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(40), nullable=False)
    budget_note = db.Column(db.String(150), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(30), default="New")  # New, Contacted, Closed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __str__(self):
        return f"{self.client_name} ({self.phone})"
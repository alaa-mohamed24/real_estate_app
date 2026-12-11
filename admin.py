import os
import uuid
import cloudinary
import cloudinary.uploader
from wtforms.validators import Optional
from functools import wraps
from flask import Response, current_app, request, url_for
from flask_admin import Admin, AdminIndexView
from flask_admin.contrib.sqla import ModelView
from wtforms.fields import FloatField, MultipleFileField
from wtforms import FileField
from flask import url_for
from datetime import datetime, timedelta, timezone
from flask import flash
from flask_admin.actions import action
from markupsafe import Markup
from models import (

    FINISHING_OPTIONS,
    PAYMENT_TYPES,
    PROPERTY_TYPES,
    
    Lead,
    Property,
    PropertyImage,
    db,
    DELIVERY_STATUS_OPTIONS
)


def _check_auth(username, password):
    return (
        username == current_app.config["ADMIN_USERNAME"]
        and password == current_app.config["ADMIN_PASSWORD"]
    )


def _authenticate():
    return Response(
        "Admin authentication required.",
        401,
        {"WWW-Authenticate": 'Basic realm="Real Estate Admin"'},
    )


class ProtectedModelView(ModelView):
    def is_accessible(self):
        auth = request.authorization
        if not auth or not _check_auth(auth.username, auth.password):
            return False
        return True

    def inaccessible_callback(self, name, **kwargs):
        return _authenticate()


from wtforms.fields import FloatField

class PropertyAdmin(ProtectedModelView):
    column_list = [
        "id",
        "title",
        "offer_type",
        "property_type",
        "finishing",
        "payment_type",
        "price",
        "currency",
        "area_sqm",
        "location",
        "is_featured",
        "is_sold",
        "delivery_status"
    ]

    column_searchable_list = ["title", "location"]
    column_filters = ["offer_type", "property_type", "finishing", "payment_type", "is_featured", "is_sold", "delivery_status"]
    form_excluded_columns = ["images", "leads", "created_at"]

    form_choices = {
        "property_type": PROPERTY_TYPES,
        "finishing": FINISHING_OPTIONS,
        "payment_type": PAYMENT_TYPES,
        "offer_type": [
            ("sale", "Sale"),
            ("rent", "Rent"),
        ],
        "delivery_status": DELIVERY_STATUS_OPTIONS,
    }

    form_overrides = {
        "price": FloatField,
        "area_sqm": FloatField,
    }

    def on_model_change(self, form, model, is_created):
        if not model.currency:
            model.currency = "EGP"
        if model.price is None:
            raise ValueError("Please enter a valid numeric price.")
        if model.area_sqm is None:
            raise ValueError("Please enter a valid area in sqm.")
        if model.is_sold is None:
            model.is_sold = False

    @action(
        "bring_to_top",
        "Bring to Top",
        "Move selected properties to the top of their section?",
    )
    def action_bring_to_top(self, ids):
        try:
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            ordered_ids = sorted(int(i) for i in ids)
            for idx, prop_id in enumerate(ordered_ids):
                prop = self.session.query(Property).get(prop_id)
                if prop:
                    prop.created_at = now + timedelta(seconds=idx)
            self.session.commit()
            flash("Selected properties moved to top.", "success")
        except Exception as ex:
            self.session.rollback()
            flash(f"Failed to move properties: {ex}", "error")

            

class PropertyImageAdmin(ProtectedModelView):
    column_list = ["id", "property", "image_filename", "is_main", "uploaded_at"]
    form_extra_fields = {
        "upload": FileField("Single Image (PNG, JPG, JPEG, WEBP)"),
        "uploads": MultipleFileField("Multiple Images (Select several files at once)"),
    }
    form_excluded_columns = ["image_filename", "uploaded_at"]

    def _allowed_file(self, filename):
        if "." not in filename:
            return False
        ext = filename.rsplit(".", 1)[1].lower()
        return ext in current_app.config["ALLOWED_EXTENSIONS"]

    def _configure_cloudinary(self):
        cloud_name = current_app.config.get("CLOUDINARY_CLOUD_NAME")
        api_key = current_app.config.get("CLOUDINARY_API_KEY")
        api_secret = current_app.config.get("CLOUDINARY_API_SECRET")
        print("DEBUG CLOUDINARY:", bool(cloud_name), bool(api_key), bool(api_secret))
        if cloud_name and api_key and api_secret:
            cloudinary.config(
                cloud_name=cloud_name,
                api_key=api_key,
                api_secret=api_secret,
                secure=True,
            )
            return True
        return False

    def _save_file(self, file_data):
        if not self._allowed_file(file_data.filename):
            raise ValueError(f"Unsupported image format: {file_data.filename}")

        if self._configure_cloudinary():
            try:
                result = cloudinary.uploader.upload(
                    file_data,
                    folder="real_estate_properties",
                    resource_type="image",
                )
                return result["secure_url"]
            except Exception as e:
                print("CLOUDINARY UPLOAD FAILED, FALLING BACK TO LOCAL:", e)
                try:
                    file_data.stream.seek(0)
                except Exception:
                    pass

        upload_dir = current_app.config["UPLOAD_FOLDER"]
        os.makedirs(upload_dir, exist_ok=True)

        ext = file_data.filename.rsplit(".", 1)[1].lower()
        unique_name = f"{uuid.uuid4().hex}.{ext}"
        save_path = os.path.join(upload_dir, unique_name)
        file_data.save(save_path)
        return unique_name

    def create_form(self, obj=None):
        form = super().create_form(obj)
        if hasattr(form, "property"):
            form.property.allow_blank = True
            form.property.blank_text = "-- Select Property --"
        return form

    def _set_single_main_image(self, property_id, new_main_image_id=None):
        q = PropertyImage.query.filter_by(property_id=property_id, is_main=True)
        if new_main_image_id is not None:
            q = q.filter(PropertyImage.id != new_main_image_id)
        for img in q.all():
            img.is_main = False

    def create_model(self, form):
        multi_files = [
            f for f in (form.uploads.data or []) if getattr(f, "filename", "")
        ]
        single_file = (
            form.upload.data
            if form.upload.data and getattr(form.upload.data, "filename", "")
            else None
        )

        if not single_file and not multi_files:
            raise ValueError("Please choose at least one image file to upload.")

        prop = form.property.data
        if not prop:
            raise ValueError("Please select a property.")

        created_records = []

        # 1) لو في صورة Single -> تبقى MAIN تلقائياً
        if single_file:
            saved_single = self._save_file(single_file)
            self._set_single_main_image(prop.id)
            main_record = PropertyImage(
                property_id=prop.id,
                image_filename=saved_single,
                is_main=True,
            )
            self.session.add(main_record)
            created_records.append(main_record)

        # 2) لو في صور Multiple -> تترفع معها في نفس العملية وتكون غير MAIN (إلا لو مفيش single وكان is_main متعلم عليه لأول صورة)
        for idx, f_data in enumerate(multi_files):
            saved_multi = self._save_file(f_data)
            make_main = (not single_file) and bool(form.is_main.data) and (idx == 0)
            if make_main:
                self._set_single_main_image(prop.id)
            img_record = PropertyImage(
                property_id=prop.id,
                image_filename=saved_multi,
                is_main=make_main,
            )
            self.session.add(img_record)
            created_records.append(img_record)

        self.session.commit()
        return created_records[-1]

    def on_model_change(self, form, model, is_created):
        # عند التعديل (Edit) فقط
        if not is_created:
            single_file = (
                form.upload.data
                if form.upload.data and getattr(form.upload.data, "filename", "")
                else None
            )
            if single_file:
                if model.image_filename and not model.image_filename.startswith("http"):
                    old_path = os.path.join(
                        current_app.config["UPLOAD_FOLDER"], model.image_filename
                    )
                    if os.path.exists(old_path):
                        os.remove(old_path)
                model.image_filename = self._save_file(single_file)

    def after_model_delete(self, model):
        if model.image_filename and not model.image_filename.startswith("http"):
            file_path = os.path.join(
                current_app.config["UPLOAD_FOLDER"], model.image_filename
            )
            if os.path.exists(file_path):
                os.remove(file_path)

    def _list_thumbnail(view, context, model, name):
        if not model.image_filename:
            return ""
        if model.image_filename.startswith("http"):
            img_url = model.image_filename
        else:
            img_url = url_for("static", filename="uploads/" + model.image_filename)
        return Markup(
            f'<img src="{img_url}" style="width: 75px; height: 50px; object-fit: cover; border-radius: 4px;">'
        )

    column_formatters = {
        "image_filename": _list_thumbnail
    }

class LeadAdmin(ProtectedModelView):
    column_list = [
        "id",
        "client_name",
        "phone",
        "property",
        "budget_note",
        "status",
        "created_at",
        
    ]
    column_filters = ["status", "created_at"]
    column_searchable_list = ["client_name", "phone"]


class ProtectedIndexView(AdminIndexView):
    def is_accessible(self):
        auth = request.authorization
        if not auth or not _check_auth(auth.username, auth.password):
            return False
        return True

    def inaccessible_callback(self, name, **kwargs):
        return _authenticate()


def init_admin(app):
    admin = Admin(
        app,
        name="Real Estate Admin",
        index_view=ProtectedIndexView(name="Home", url="/admin"),
    )
    admin.add_view(PropertyAdmin(Property, db.session, name="Properties"))
    admin.add_view(PropertyImageAdmin(PropertyImage, db.session, name="Property Images"))
    admin.add_view(LeadAdmin(Lead, db.session, name="Leads"))
    return admin
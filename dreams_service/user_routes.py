from flask import Blueprint, jsonify, request, g
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .models import User
from .auth import login_required

users_bp = Blueprint("users", __name__, url_prefix="/users")

# Fields a user may change, with the max length from the model
EDITABLE_FIELDS = {
    "username": 50,
    "display_name": 100,
    "avatar_url": 500,
    "bio": 300,
}


@users_bp.get("/me", strict_slashes=False)
@login_required
def get_me():
    response = jsonify(g.current_user.to_dict())
    response.headers["Cache-Control"] = "no-store"
    return response, 200


@users_bp.patch("/me", strict_slashes=False)
@login_required
def update_me():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return jsonify({"error": "Send a JSON object with the fields to update"}), 400

    unknown = [k for k in data if k not in EDITABLE_FIELDS]
    if unknown:
        return jsonify({"error": f"Cannot update: {', '.join(unknown)}"}), 400

    # Validate everything first, so a bad field changes nothing
    updates = {}
    for field, value in data.items():
        if value is not None and not isinstance(value, str):
            return jsonify({"error": f"{field} must be a string"}), 400

        value = value.strip() if value else value

        if field == "username" and not value:
            return jsonify({"error": "username cannot be empty"}), 400
        if value and len(value) > EDITABLE_FIELDS[field]:
            return jsonify({"error": f"{field} must be {EDITABLE_FIELDS[field]} characters or fewer"}), 400

        updates[field] = value or None  # empty string or null clears optional fields

    user = g.current_user

    if "username" in updates:
        taken = User.query.filter(
            User.username == updates["username"], User.id != user.id
        ).first()
        if taken:
            return jsonify({"error": "Username already taken"}), 409

    for field, value in updates.items():
        setattr(user, field, value)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Username already taken"}), 409

    return jsonify(user.to_dict()), 200


@users_bp.get("/<user_id>", strict_slashes=False)
def get_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        return jsonify({"error": "User not found"}), 404
    return jsonify(user.to_public_dict()), 200
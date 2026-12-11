from flask import Blueprint, jsonify, request, g

from .extensions import db
from .models import Dream
from .auth import login_required


dreams_bp = Blueprint("dreams", __name__, url_prefix="/dreams")


@dreams_bp.get("/health")
def health():
    return jsonify({"service": "dreams", "status": "healthy"}), 200


@dreams_bp.post("/", strict_slashes=False)
@login_required
def create_dream():
    data = request.get_json(silent=True) or {}

    required = ["title", "description", "category", "latitude", "longitude"]
    missing = [k for k in required if data.get(k) in (None, "")]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    dream = Dream(
        user_id=g.current_user.id,
        title=data["title"],
        description=data["description"],
        category=data["category"],
        latitude=data["latitude"],
        longitude=data["longitude"],
    )
    db.session.add(dream)
    db.session.commit()
    return jsonify(dream.to_dict()), 201


@dreams_bp.get("/", strict_slashes=False)
def list_dreams():
    dreams = Dream.query.all()
    return jsonify([d.to_dict() for d in dreams]), 200
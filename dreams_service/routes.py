from flask import Blueprint, jsonify, request, g
from .models import Dream, User
from .auth import login_required, admin_required
from .extensions import db
from .models import Dream
from .auth import login_required, admin_required
from sqlalchemy.orm import joinedload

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
@login_required
def list_dreams():
    dreams = (
        Dream.query
        .filter(Dream.user_id == g.current_user.id)
        .order_by(Dream.created_at.desc())
        .all()
    )
    return jsonify([d.to_dict() for d in dreams]), 200

@dreams_bp.get("/<int:dream_id>", strict_slashes=False)
@login_required
def get_dream(dream_id):
    dream = db.session.get(Dream, dream_id)
    if dream is None or dream.user_id != g.current_user.id and g.current_user.role != "admin":
        return jsonify({"error": "Dream not found"}), 404
    return jsonify(dream.to_dict()), 200

@dreams_bp.delete("/<int:dream_id>", strict_slashes=False)
@admin_required
def delete_dream(dream_id):
    dream = db.session.get(Dream, dream_id)
    if dream is None:
        return jsonify({"error": "Dream not found"}), 404
    db.session.delete(dream)
    db.session.commit()
    return jsonify({"deleted": dream_id}), 200

@dreams_bp.get("/admin-report", strict_slashes=False)
@admin_required
def admin_report():
    return jsonify({
        "message": "Admin access confirmed",
        "admin": g.current_user.username,
        "total_dreams": Dream.query.count(),
        "total_users": User.query.count(),
    }), 200
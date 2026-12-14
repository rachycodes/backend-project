from flask import Blueprint, jsonify, request, g

from .extensions import db
from .models import Dream, User
from .auth import login_required, admin_required
from .errors import api_error

dreams_bp = Blueprint("dreams", __name__, url_prefix="/dreams")

EDITABLE = ("title", "description", "category", "latitude", "longitude")
TEXT_LIMITS = {"title": 150, "description": None, "category": 50}  # None = no max
COORD_BOUNDS = {"latitude": 90, "longitude": 180}
DEFAULT_PER_PAGE = 10
MAX_PER_PAGE = 50


def parse_pagination():
    """Read ?page= and ?per_page=. Returns (page, per_page, errors)."""
    errors = {}
    values = {}

    for name, default in (("page", 1), ("per_page", DEFAULT_PER_PAGE)):
        raw = request.args.get(name)
        if raw is None:
            values[name] = default
            continue
        try:
            number = int(raw)
        except ValueError:
            errors[name] = "Must be a whole number"
            continue
        if number < 1:
            errors[name] = "Must be 1 or greater"
            continue
        values[name] = number

    if "per_page" in values and values["per_page"] > MAX_PER_PAGE:
        errors["per_page"] = f"Must be {MAX_PER_PAGE} or fewer"

    return values.get("page"), values.get("per_page"), errors

# ---------- shared helpers ----------

def validate_dream_payload(data, partial):
    """Return (clean_values, errors). partial=True for PATCH, False for POST."""
    errors = {}
    clean = {}

    for key in data:
        if key not in EDITABLE:
            errors[key] = "Unknown or read-only field"

    if not partial:
        for field in EDITABLE:
            if data.get(field) in (None, ""):
                errors[field] = "This field is required"

    for field in EDITABLE:
        if field not in data or field in errors:
            continue
        value = data[field]

        if field in TEXT_LIMITS:
            if not isinstance(value, str) or not value.strip():
                errors[field] = "Must be a non-empty string"
                continue
            value = value.strip()
            limit = TEXT_LIMITS[field]
            if limit and len(value) > limit:
                errors[field] = f"Must be {limit} characters or fewer"
                continue
        else:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                errors[field] = "Must be a number"
                continue
            bound = COORD_BOUNDS[field]
            if not -bound <= value <= bound:
                errors[field] = f"Must be between -{bound} and {bound}"
                continue

        clean[field] = value

    return clean, errors


def read_json_object():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def get_owned_dream(dream_id):
    """One lookup for read, update, and delete. Returns (dream, error_response)."""
    dream = db.session.get(Dream, dream_id)
    if dream is None:
        return None, api_error("Dream not found", 404)
    # To let admins through too, add:  and g.current_user.role != "admin"
    if dream.user_id != g.current_user.id:
        return None, api_error("You do not have permission to access this dream", 403)
    return dream, None


# ---------- routes ----------

@dreams_bp.get("/health")
def health():
    return jsonify({"service": "dreams", "status": "healthy"}), 200


@dreams_bp.post("/", strict_slashes=False)
@login_required
def create_dream():
    data = read_json_object()
    if data is None:
        return api_error("Request body must be a JSON object", 400)

    clean, errors = validate_dream_payload(data, partial=False)
    if errors:
        return api_error("Validation failed", 400, errors)

    dream = Dream(user_id=g.current_user.id, **clean)
    db.session.add(dream)
    db.session.commit()
    return jsonify(dream.to_dict()), 201


@dreams_bp.get("/", strict_slashes=False)
@login_required
def list_dreams():
    page, per_page, errors = parse_pagination()
    if errors:
        return api_error("Validation failed", 400, errors)

    pagination = (
        Dream.query
        .filter(Dream.user_id == g.current_user.id)
        .order_by(Dream.created_at.desc(), Dream.id.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )

    return jsonify({
        "items": [d.to_dict() for d in pagination.items],
        "page": pagination.page,
        "per_page": pagination.per_page,
        "total": pagination.total,
        "pages": pagination.pages,
        "has_next": pagination.has_next,
        "has_prev": pagination.has_prev,
    }), 200


@dreams_bp.get("/<int:dream_id>", strict_slashes=False)
@login_required
def get_dream(dream_id):
    dream, err = get_owned_dream(dream_id)
    if err:
        return err
    return jsonify(dream.to_dict()), 200


@dreams_bp.patch("/<int:dream_id>", strict_slashes=False)
@login_required
def update_dream(dream_id):
    dream, err = get_owned_dream(dream_id)
    if err:
        return err

    data = read_json_object()
    if data is None:
        return api_error("Request body must be a JSON object", 400)
    if not data:
        return api_error("No fields to update", 400)

    clean, errors = validate_dream_payload(data, partial=True)
    if errors:
        return api_error("Validation failed", 400, errors)

    for field, value in clean.items():
        setattr(dream, field, value)
    db.session.commit()
    return jsonify(dream.to_dict()), 200


@dreams_bp.delete("/<int:dream_id>", strict_slashes=False)
@login_required
def delete_dream(dream_id):
    dream, err = get_owned_dream(dream_id)
    if err:
        return err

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
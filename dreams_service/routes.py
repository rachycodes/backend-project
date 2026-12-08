from flask import Blueprint, jsonify
from .models import Dream

dreams_bp = Blueprint(
    "dreams",
    __name__,
    url_prefix="/dreams"
)


@dreams_bp.get("/health")
def health():
    return jsonify({
        "service": "dreams",
        "status": "healthy"
    }), 200


@dreams_bp.get("/")
def list_dreams():
    dreams = Dream.query.all()

    return jsonify([
        dream.to_dict()
        for dream in dreams
    ]), 200
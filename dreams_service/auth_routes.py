import os

import requests
from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError
from .auth import login_required
from .extensions import db
from .models import User
from .auth import create_token

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def supabase_headers():
    return {
        "apikey": os.getenv("SUPABASE_ANON_KEY"),
        "Content-Type": "application/json",
    }


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    username = (data.get("username") or "").strip()
    display_name = (data.get("display_name") or "").strip() or None

    if not email or not password or not username:
        return jsonify({"error": "email, password, and username are required"}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Username already taken"}), 409

    # 1. Create the account in Supabase Auth
    resp = requests.post(
        f"{os.getenv('SUPABASE_URL')}/auth/v1/signup",
        headers=supabase_headers(),
        json={"email": email, "password": password},
        timeout=10,
    )
    body = resp.json()
    if resp.status_code not in (200, 201):
        msg = body.get("msg") or body.get("error_description") or "Sign up failed"
        return jsonify({"error": msg}), 400

    supa_user = body.get("user") or body
    user_id = supa_user["id"]

    # 2. Save the profile row using Supabase's id
    user = User(id=user_id, email=email, username=username, display_name=display_name)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Username or email already in use"}), 409

    # 3. Issue our own token, but only if Supabase says the account is usable
    #    (with email confirmation on, no session comes back yet)
    token = create_token(user) if body.get("access_token") else None

    return jsonify({"user": user.to_dict(), "token": token}), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "email and password are required"}), 400

    # 1. Supabase checks the password
    resp = requests.post(
        f"{os.getenv('SUPABASE_URL')}/auth/v1/token?grant_type=password",
        headers=supabase_headers(),
        json={"email": email, "password": password},
        timeout=10,
    )
    body = resp.json()
    if resp.status_code != 200:
        return jsonify({"error": "Invalid email or password"}), 401

    # 2. Find the profile row (create it if this account has none yet)
    user = User.query.filter_by(email=email).first()
    if user is None:
        user = User(
            id=body["user"]["id"],
            email=email,
            username=email.split("@")[0],
        )
        db.session.add(user)
        db.session.commit()

    # 3. Issue our own JWT
    return jsonify({"token": create_token(user), "user": user.to_dict()}), 200

from .auth import login_required, admin_required

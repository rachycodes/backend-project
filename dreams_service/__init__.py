from flask import Flask
from dotenv import load_dotenv
from flask import jsonify
from werkzeug.exceptions import HTTPException
load_dotenv()

from .config import DevelopmentConfig
from .extensions import db, migrate, cors


def create_app(config_class=DevelopmentConfig):
    app = Flask(__name__)
    app.config.from_object(config_class)

    print("Active config class:", config_class.__name__)

    # Initialize extensions (after the config is loaded)
    db.init_app(app)
    migrate.init_app(app, db)
    cors.init_app(app)

    # Import models and blueprints inside the function
    from . import models
    from .routes import dreams_bp
    from .auth_routes import auth_bp
    from .user_routes import users_bp

    app.register_blueprint(dreams_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        return jsonify({"error": e.name, "message": e.description}), e.code

    @app.errorhandler(Exception)
    def handle_unexpected_error(e):
        app.logger.exception(e)  # full traceback still shows in your terminal
        return jsonify({"error": "Internal server error"}), 500
    return app
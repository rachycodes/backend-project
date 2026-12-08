
from flask import Flask
from dotenv import load_dotenv

from .config import DevelopmentConfig
from .extensions import db, migrate, cors


def create_app(config_class=DevelopmentConfig):
    load_dotenv()

    app = Flask(__name__)

    app.config.from_object(config_class)

    # Debugging: check configuration
    print("Active config class:", config_class.__name__)
    print("DB URI in app:", app.config["SQLALCHEMY_DATABASE_URI"])

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    cors.init_app(app)

    # Register models and blueprints
    from . import models
    from .routes import dreams_bp

    app.register_blueprint(dreams_bp)

    return app

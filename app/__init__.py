import os

from flask import Flask, jsonify

from .models import db


def create_app(config=None):
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///dev.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["CURRENCY_API_URL"] = os.getenv(
        "CURRENCY_API_URL", "https://api.frankfurter.dev/v1/latest"
    )
    app.config["CURRENCY_API_TIMEOUT"] = float(os.getenv("CURRENCY_API_TIMEOUT", "5"))
    if config:
        app.config.update(config)

    db.init_app(app)

    from .docs import docs_bp
    from .routes import bp

    app.register_blueprint(bp)
    app.register_blueprint(docs_bp)

    @app.errorhandler(404)
    def not_found(_):
        return jsonify(error="not found"), 404

    with app.app_context():
        db.create_all()

    return app

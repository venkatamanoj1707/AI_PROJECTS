"""Flask application factory."""
from flask import Flask
from config import Config
from app.db import close_db, init_db


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    app.instance_path = str(app.instance_path)
    import os
    os.makedirs(app.instance_path, exist_ok=True)

    from app.routes import bp
    app.register_blueprint(bp)
    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db()

    return app

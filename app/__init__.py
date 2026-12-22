import os

import click
from flask import Flask, jsonify, render_template
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import text

from config import Config, ProductionConfig

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "warning"
csrf = CSRFProtect()


def create_app(config_object=None):
    app = Flask(__name__)
    production = os.getenv("APP_ENV", os.getenv("FLASK_ENV", "")).lower() == "production"
    app.config.from_object(config_object or (ProductionConfig if production else Config))
    if production and config_object is None:
        if not os.getenv("SECRET_KEY"):
            raise RuntimeError("SECRET_KEY must be configured for production.")
        if not os.getenv("DATABASE_URL", "").startswith("mysql"):
            raise RuntimeError("A MySQL DATABASE_URL must be configured for production.")
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    from app import models
    from app.routes.admin import admin_bp
    from app.routes.auth import auth_bp
    from app.routes.public import public_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    @app.get("/healthz")
    def healthcheck():
        try:
            db.session.execute(text("SELECT 1"))
        except SQLAlchemyError:
            db.session.rollback()
            app.logger.exception("Health check database query failed")
            return jsonify(status="unavailable"), 503
        return jsonify(status="ok"), 200

    @app.context_processor
    def inject_site_settings():
        return {
            "site_settings": models.SiteSettings.query.first(),
            "unread_message_count": models.ContactMessage.query.filter_by(is_read=False).count(),
        }

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(_error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    @app.errorhandler(413)
    def file_too_large(_error):
        return render_template("errors/403.html", message="The uploaded file exceeds the 8 MB size limit."), 413

    @app.errorhandler(CSRFError)
    def csrf_error(_error):
        return render_template("errors/403.html", message="Your form session expired. Please try again."), 400

    @app.cli.command("init-db")
    def init_db():
        """Create tables and ensure the initial administrator exists."""
        db.create_all()
        if not models.SiteSettings.query.first():
            db.session.add(models.SiteSettings())
        if not models.AboutProfile.query.first():
            db.session.add(models.AboutProfile())
        username = os.getenv("INITIAL_ADMIN_USERNAME")
        password = os.getenv("INITIAL_ADMIN_PASSWORD")
        email = os.getenv("INITIAL_ADMIN_EMAIL", "")
        if username and password and len(password) < 12:
            raise click.ClickException("INITIAL_ADMIN_PASSWORD must contain at least 12 characters.")
        if username and password and not models.AdminUser.query.filter_by(username=username).first():
            user = models.AdminUser(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
        db.session.commit()
        click.echo("Database initialized. Initial admin created only when credentials were configured and no matching user existed.")

    @app.cli.command("create-admin")
    @click.option("--username", prompt=True)
    @click.option("--email", prompt=True)
    @click.password_option()
    def create_admin(username, email, password):
        """Create an administrator from the local command line."""
        if len(password) < 12:
            raise click.ClickException("Administrator passwords must contain at least 12 characters.")
        if models.AdminUser.query.filter_by(username=username).first():
            raise click.ClickException("That username already exists.")
        user = models.AdminUser(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo("Administrator created.")

    return app

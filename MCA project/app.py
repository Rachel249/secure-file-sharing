from flask import Flask, render_template, request, flash, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user
from flask_migrate import Migrate
from datetime import datetime

from extensions import db


# Initialize extensions
login_manager = LoginManager()
migrate = Migrate()

def create_app():
    app = Flask(__name__)
    app.config.from_object('config.Config')

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'

    migrate.init_app(app, db)

    from models.user import User
    from models.file import File
    from models.audit_log import AuditLog
    from models.storage_plan import StoragePlan
    from models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Blueprint imports
    from routes.auth import auth_bp
    from routes.files import files_bp
    from routes.share import share_bp
    from blueprints.payments import payments_bp

    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(files_bp)
    app.register_blueprint(share_bp)
    app.register_blueprint(payments_bp, url_prefix='/payments')

    @app.route('/')
    def index():
        if current_user.is_authenticated:
            return redirect(url_for('files.dashboard'))
        return redirect(url_for('auth.login'))

    @app.errorhandler(404)
    def not_found(error):
        return render_template('404.html'), 404

    @app.errorhandler(500)
    def internal_error(error):
        return render_template('500.html'), 500

    @app.context_processor
    def inject_now():
        return {'now': datetime.utcnow()}

    @app.context_processor
    def inject_total_users():
        from models.user import User
        total_users = User.query.count()
        return {"total_users": total_users}

    return app
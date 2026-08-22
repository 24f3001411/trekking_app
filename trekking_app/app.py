import os
from flask import Flask
from werkzeug.security import generate_password_hash

from extensions import db, login_manager
from models import User


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'

    basedir = os.path.abspath(os.path.dirname(__file__))
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'trekking.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'info'

    from routes.main import main_bp
    from routes.auth import auth_bp
    from routes.admin import admin_bp
    from routes.staff import staff_bp
    from routes.user import user_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(user_bp)

    with app.app_context():
        db.create_all()
        seed_admin()

    return app


def seed_admin():
    """Admin must pre-exist in the DB -- no admin self-registration."""
    if not User.query.filter_by(role='admin').first():
        admin = User(
            name='Administrator',
            email='admin@trek.com',
            phone='9999999999',
            password_hash=generate_password_hash('admin123'),
            role='admin',
            status='approved',
        )
        db.session.add(admin)
        db.session.commit()
        print(">>> Seeded default admin -> email: admin@trek.com | password: admin123")


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


app = create_app()

if __name__ == '__main__':
    app.run(debug=True)

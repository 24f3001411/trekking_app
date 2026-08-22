from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db
from models import User

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Self-registration for Trek Staff and Trekkers only (Admin cannot be created here)."""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', 'trekker')

        if role not in ('staff', 'trekker'):
            role = 'trekker'

        if not name or not email or not password:
            flash('Please fill in all required fields.', 'danger')
            return redirect(url_for('auth.register'))

        if User.query.filter_by(email=email).first():
            flash('An account with that email already exists.', 'danger')
            return redirect(url_for('auth.register'))

        # Trek staff need admin approval before dashboard access; trekkers are active immediately
        status = 'pending' if role == 'staff' else 'active'

        user = User(
            name=name, email=email, phone=phone,
            password_hash=generate_password_hash(password),
            role=role, status=status,
        )
        db.session.add(user)
        db.session.commit()

        if role == 'staff':
            flash('Registration successful! Please wait for admin approval before logging in.', 'info')
        else:
            flash('Registration successful! You can now log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('auth.dashboard_redirect'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        user = User.query.filter_by(email=email).first()

        if not user or not check_password_hash(user.password_hash, password):
            flash('Invalid email or password.', 'danger')
            return redirect(url_for('auth.login'))

        if user.status == 'blacklisted':
            flash('Your account has been blacklisted. Contact the admin.', 'danger')
            return redirect(url_for('auth.login'))

        if user.role == 'staff' and user.status == 'pending':
            flash('Your staff account is awaiting admin approval.', 'warning')
            return redirect(url_for('auth.login'))

        login_user(user)
        flash(f'Welcome back, {user.name}!', 'success')
        return redirect(url_for('auth.dashboard_redirect'))

    return render_template('auth/login.html')


@auth_bp.route('/dashboard')
@login_required
def dashboard_redirect():
    """Send each role to its own dashboard."""
    if current_user.role == 'admin':
        return redirect(url_for('admin.dashboard'))
    if current_user.role == 'staff':
        return redirect(url_for('staff.dashboard'))
    return redirect(url_for('user.dashboard'))


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))

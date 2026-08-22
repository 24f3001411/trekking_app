from functools import wraps
from flask import redirect, url_for, flash, abort
from flask_login import current_user


def role_required(*roles):
    """Restrict a route to one or more roles. Also blocks unapproved/blacklisted accounts."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth.login'))
            if current_user.role not in roles:
                abort(403)
            if current_user.status == 'blacklisted':
                flash('Your account has been blacklisted. Contact the admin.', 'danger')
                return redirect(url_for('auth.logout'))
            if current_user.role == 'staff' and current_user.status == 'pending':
                flash('Your account is awaiting admin approval.', 'warning')
                return redirect(url_for('main.index'))
            return f(*args, **kwargs)
        return wrapped
    return decorator

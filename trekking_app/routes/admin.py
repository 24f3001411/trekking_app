from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from extensions import db
from models import User, Trek, Booking
from decorators import role_required

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


@admin_bp.route('/dashboard')
@login_required
@role_required('admin')
def dashboard():
    total_treks = Trek.query.count()
    total_users = User.query.filter_by(role='trekker').count()
    total_staff = User.query.filter_by(role='staff').count()
    total_bookings = Booking.query.count()
    pending_staff = User.query.filter_by(role='staff', status='pending').count()
    return render_template('admin/dashboard.html',
                            total_treks=total_treks, total_users=total_users,
                            total_staff=total_staff, total_bookings=total_bookings,
                            pending_staff=pending_staff)


# ---------- Trek management ----------

@admin_bp.route('/treks')
@login_required
@role_required('admin')
def treks():
    q = request.args.get('q', '').strip()
    query = Trek.query
    if q:
        like = f'%{q}%'
        query = query.filter((Trek.name.ilike(like)) | (Trek.location.ilike(like)))
    all_treks = query.order_by(Trek.id.desc()).all()
    approved_staff = User.query.filter_by(role='staff', status='approved').all()
    return render_template('admin/treks.html', treks=all_treks, q=q, approved_staff=approved_staff)


@admin_bp.route('/treks/new', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def new_trek():
    if request.method == 'POST':
        try:
            slots = int(request.form.get('total_slots', 0))
            duration = int(request.form.get('duration', 0))
            start_date = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date()
            end_date = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date()
        except (ValueError, TypeError):
            flash('Please enter valid numeric/date values.', 'danger')
            return redirect(url_for('admin.new_trek'))

        trek = Trek(
            name=request.form.get('name', '').strip(),
            location=request.form.get('location', '').strip(),
            difficulty=request.form.get('difficulty', 'Easy'),
            duration=duration,
            total_slots=slots,
            available_slots=slots,
            start_date=start_date,
            end_date=end_date,
            description=request.form.get('description', '').strip(),
            status='Pending',
        )
        db.session.add(trek)
        db.session.commit()
        flash('Trek created successfully.', 'success')
        return redirect(url_for('admin.treks'))

    return render_template('admin/trek_form.html', trek=None)


@admin_bp.route('/treks/<int:trek_id>/edit', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def edit_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if request.method == 'POST':
        try:
            new_total = int(request.form.get('total_slots', trek.total_slots))
            duration = int(request.form.get('duration', trek.duration))
            start_date = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date()
            end_date = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date()
        except (ValueError, TypeError):
            flash('Please enter valid numeric/date values.', 'danger')
            return redirect(url_for('admin.edit_trek', trek_id=trek.id))

        # keep available_slots consistent if total capacity changes
        booked_count = sum(1 for b in trek.bookings if b.status == 'Booked')
        trek.name = request.form.get('name', '').strip()
        trek.location = request.form.get('location', '').strip()
        trek.difficulty = request.form.get('difficulty', trek.difficulty)
        trek.duration = duration
        trek.total_slots = new_total
        trek.available_slots = max(new_total - booked_count, 0)
        trek.start_date = start_date
        trek.end_date = end_date
        trek.description = request.form.get('description', '').strip()
        db.session.commit()
        flash('Trek updated successfully.', 'success')
        return redirect(url_for('admin.treks'))

    return render_template('admin/trek_form.html', trek=trek)


@admin_bp.route('/treks/<int:trek_id>/delete', methods=['POST'])
@login_required
@role_required('admin')
def delete_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    db.session.delete(trek)
    db.session.commit()
    flash('Trek removed.', 'info')
    return redirect(url_for('admin.treks'))


@admin_bp.route('/treks/<int:trek_id>/assign', methods=['POST'])
@login_required
@role_required('admin')
def assign_staff(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    staff_id = request.form.get('staff_id')
    if staff_id:
        trek.assigned_staff_id = int(staff_id)
        if trek.status == 'Pending':
            trek.status = 'Approved'
        db.session.commit()
        flash('Staff assigned to trek.', 'success')
    else:
        flash('Please select a staff member.', 'danger')
    return redirect(url_for('admin.treks'))


# ---------- Staff management ----------

@admin_bp.route('/staff')
@login_required
@role_required('admin')
def staff_list():
    q = request.args.get('q', '').strip()
    query = User.query.filter_by(role='staff')
    if q:
        like = f'%{q}%'
        query = query.filter((User.name.ilike(like)) | (User.email.ilike(like)))
    staff = query.order_by(User.id.desc()).all()
    return render_template('admin/staff.html', staff=staff)


@admin_bp.route('/staff/<int:staff_id>/approve', methods=['POST'])
@login_required
@role_required('admin')
def approve_staff(staff_id):
    staff = User.query.filter_by(id=staff_id, role='staff').first_or_404()
    staff.status = 'approved'
    db.session.commit()
    flash(f'{staff.name} approved as trek staff.', 'success')
    return redirect(url_for('admin.staff_list'))


@admin_bp.route('/staff/<int:staff_id>/blacklist', methods=['POST'])
@login_required
@role_required('admin')
def blacklist_staff(staff_id):
    staff = User.query.filter_by(id=staff_id, role='staff').first_or_404()
    staff.status = 'blacklisted'
    db.session.commit()
    flash(f'{staff.name} has been blacklisted.', 'warning')
    return redirect(url_for('admin.staff_list'))


@admin_bp.route('/staff/<int:staff_id>/reinstate', methods=['POST'])
@login_required
@role_required('admin')
def reinstate_staff(staff_id):
    staff = User.query.filter_by(id=staff_id, role='staff').first_or_404()
    staff.status = 'approved'
    db.session.commit()
    flash(f'{staff.name} reinstated.', 'success')
    return redirect(url_for('admin.staff_list'))


# ---------- User (trekker) management ----------

@admin_bp.route('/users')
@login_required
@role_required('admin')
def users_list():
    q = request.args.get('q', '').strip()
    query = User.query.filter_by(role='trekker')
    if q:
        like = f'%{q}%'
        query = query.filter((User.name.ilike(like)) | (User.email.ilike(like)))
    users = query.order_by(User.id.desc()).all()
    return render_template('admin/users.html', users=users)


@admin_bp.route('/users/<int:user_id>/blacklist', methods=['POST'])
@login_required
@role_required('admin')
def blacklist_user(user_id):
    u = User.query.filter_by(id=user_id, role='trekker').first_or_404()
    u.status = 'blacklisted'
    db.session.commit()
    flash(f'{u.name} has been blacklisted.', 'warning')
    return redirect(url_for('admin.users_list'))


@admin_bp.route('/users/<int:user_id>/reinstate', methods=['POST'])
@login_required
@role_required('admin')
def reinstate_user(user_id):
    u = User.query.filter_by(id=user_id, role='trekker').first_or_404()
    u.status = 'active'
    db.session.commit()
    flash(f'{u.name} reinstated.', 'success')
    return redirect(url_for('admin.users_list'))


@admin_bp.route('/bookings')
@login_required
@role_required('admin')
def all_bookings():
    bookings = Booking.query.order_by(Booking.id.desc()).all()
    return render_template('admin/bookings.html', bookings=bookings)

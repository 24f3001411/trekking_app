from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from extensions import db
from models import Trek, Booking
from decorators import role_required

staff_bp = Blueprint('staff', __name__, url_prefix='/staff')


@staff_bp.route('/dashboard')
@login_required
@role_required('staff')
def dashboard():
    my_treks = Trek.query.filter_by(assigned_staff_id=current_user.id).order_by(Trek.start_date.asc()).all()
    return render_template('staff/dashboard.html', treks=my_treks)


@staff_bp.route('/treks/<int:trek_id>')
@login_required
@role_required('staff')
def trek_detail(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if trek.assigned_staff_id != current_user.id:
        flash('You are not assigned to this trek.', 'danger')
        return redirect(url_for('staff.dashboard'))
    participants = [b for b in trek.bookings if b.status != 'Cancelled']
    return render_template('staff/trek_detail.html', trek=trek, participants=participants)


@staff_bp.route('/treks/<int:trek_id>/update', methods=['POST'])
@login_required
@role_required('staff')
def update_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)
    if trek.assigned_staff_id != current_user.id:
        flash('You are not assigned to this trek.', 'danger')
        return redirect(url_for('staff.dashboard'))

    action = request.form.get('action')

    if action == 'update_slots':
        try:
            new_total = int(request.form.get('total_slots'))
        except (TypeError, ValueError):
            flash('Invalid slot number.', 'danger')
            return redirect(url_for('staff.trek_detail', trek_id=trek.id))
        booked_count = sum(1 for b in trek.bookings if b.status == 'Booked')
        if new_total < booked_count:
            flash(f'Cannot set total slots below current bookings ({booked_count}).', 'danger')
            return redirect(url_for('staff.trek_detail', trek_id=trek.id))
        trek.total_slots = new_total
        trek.available_slots = new_total - booked_count
        db.session.commit()
        flash('Slots updated.', 'success')

    elif action == 'open':
        trek.status = 'Open'
        db.session.commit()
        flash('Trek is now Open for booking.', 'success')

    elif action == 'close':
        trek.status = 'Closed'
        db.session.commit()
        flash('Trek is now Closed.', 'info')

    elif action == 'complete':
        trek.status = 'Completed'
        for b in trek.bookings:
            if b.status == 'Booked':
                b.status = 'Completed'
        db.session.commit()
        flash('Trek marked as Completed.', 'success')

    return redirect(url_for('staff.trek_detail', trek_id=trek.id))

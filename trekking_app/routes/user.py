from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db
from models import Trek, Booking
from decorators import role_required

user_bp = Blueprint('user', __name__, url_prefix='/user')


@user_bp.route('/dashboard')
@login_required
@role_required('trekker')
def dashboard():
    available_treks = Trek.query.filter_by(status='Open').order_by(Trek.start_date.asc()).all()
    my_bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.id.desc()).all()
    return render_template('user/dashboard.html', available_treks=available_treks, bookings=my_bookings)


@user_bp.route('/treks')
@login_required
@role_required('trekker')
def browse_treks():
    q = request.args.get('q', '').strip()
    difficulty = request.args.get('difficulty', '')
    location = request.args.get('location', '').strip()

    query = Trek.query.filter_by(status='Open')
    if q:
        query = query.filter(Trek.name.ilike(f'%{q}%'))
    if location:
        query = query.filter(Trek.location.ilike(f'%{location}%'))
    if difficulty:
        query = query.filter_by(difficulty=difficulty)

    treks = query.order_by(Trek.start_date.asc()).all()
    already_booked_ids = {b.trek_id for b in current_user.bookings if b.status == 'Booked'}
    return render_template('user/treks.html', treks=treks, q=q, difficulty=difficulty,
                            location=location, booked_ids=already_booked_ids)


@user_bp.route('/treks/<int:trek_id>/book', methods=['POST'])
@login_required
@role_required('trekker')
def book_trek(trek_id):
    trek = Trek.query.get_or_404(trek_id)

    if trek.status != 'Open':
        flash('This trek is not open for booking.', 'danger')
        return redirect(url_for('user.browse_treks'))

    if trek.available_slots <= 0:
        flash('Sorry, this trek is fully booked.', 'danger')
        return redirect(url_for('user.browse_treks'))

    existing = Booking.query.filter_by(user_id=current_user.id, trek_id=trek.id, status='Booked').first()
    if existing:
        flash('You have already booked this trek.', 'warning')
        return redirect(url_for('user.browse_treks'))

    booking = Booking(user_id=current_user.id, trek_id=trek.id, status='Booked')
    trek.available_slots -= 1  # prevent overbooking
    db.session.add(booking)
    db.session.commit()
    flash(f'Successfully booked "{trek.name}"!', 'success')
    return redirect(url_for('user.my_bookings'))


@user_bp.route('/bookings')
@login_required
@role_required('trekker')
def my_bookings():
    bookings = Booking.query.filter_by(user_id=current_user.id).order_by(Booking.id.desc()).all()
    return render_template('user/bookings.html', bookings=bookings)


@user_bp.route('/bookings/<int:booking_id>/cancel', methods=['POST'])
@login_required
@role_required('trekker')
def cancel_booking(booking_id):
    booking = Booking.query.filter_by(id=booking_id, user_id=current_user.id).first_or_404()
    if booking.status == 'Booked':
        booking.status = 'Cancelled'
        booking.trek.available_slots += 1  # free up the slot
        db.session.commit()
        flash('Booking cancelled.', 'info')
    return redirect(url_for('user.my_bookings'))


@user_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@role_required('trekker')
def profile():
    if request.method == 'POST':
        current_user.name = request.form.get('name', current_user.name).strip()
        current_user.phone = request.form.get('phone', current_user.phone).strip()

        new_password = request.form.get('new_password', '').strip()
        if new_password:
            current_user.password_hash = generate_password_hash(new_password)

        db.session.commit()
        flash('Profile updated.', 'success')
        return redirect(url_for('user.profile'))

    return render_template('user/profile.html')

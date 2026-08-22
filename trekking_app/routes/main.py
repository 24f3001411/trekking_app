from flask import Blueprint, render_template, request
from models import Trek

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Public landing page - shows Open treks. Anyone can browse, must log in to book."""
    q = request.args.get('q', '').strip()
    difficulty = request.args.get('difficulty', '')

    query = Trek.query.filter_by(status='Open')
    if q:
        like = f'%{q}%'
        query = query.filter((Trek.name.ilike(like)) | (Trek.location.ilike(like)))
    if difficulty:
        query = query.filter_by(difficulty=difficulty)

    treks = query.order_by(Trek.start_date.asc()).all()
    return render_template('index.html', treks=treks, q=q, difficulty=difficulty)

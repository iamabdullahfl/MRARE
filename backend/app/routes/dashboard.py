from flask import Blueprint, jsonify, request
from sqlalchemy import func
from app import db
from app.models.database import User, Interaction, Activity

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/activities')
def get_activities():
    activities = Activity.query.order_by(Activity.timestamp.desc()).limit(10).all()
    return jsonify([
        {
            "type":        a.type,
            "description": a.description,
            "timestamp":   a.timestamp.isoformat()
        }
        for a in activities
    ]), 200

@dashboard_bp.route('/user')
def get_user():
    user_id = request.args.get('id', 1)
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify({
        "id":    user.id,
        "name":  user.name,
        "isPro": user.is_pro
    }), 200

@dashboard_bp.route('/total-users')
def get_total_users():
    return jsonify({"totalUsers": User.query.count()}), 200

@dashboard_bp.route('/total-items')
def get_total_items():
    return jsonify({"totalItems": Interaction.query.distinct(Interaction.item_url).count()}), 200

@dashboard_bp.route('/total-interactions')
def get_total_interactions():
    return jsonify({"totalInteractions": Interaction.query.count()}), 200

@dashboard_bp.route('/average-match-score')
def get_average_match_score():
    result = db.session.query(func.avg(Interaction.match_score)).scalar()
    return jsonify({"averageMatchScore": result or 0}), 200
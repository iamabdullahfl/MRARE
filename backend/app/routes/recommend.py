from flask import Blueprint, jsonify, request
from datetime import datetime
from urllib.parse import urlparse
from app import db
from app.models.database import Interaction, Item
from app.services.fetcher import search

recommendation_bp = Blueprint('recommendation', __name__)


def _extract_domain(url: str) -> str:
    try:
        return urlparse(url).netloc
    except Exception:
        return ""


@recommendation_bp.route('/recommend', methods=['POST'])
def recommend():
    data = request.get_json(silent=True) or {}

    query = data.get('query', '').strip()
    if not query:
        return jsonify({"error": "Query is required"}), 400

    try:
        max_results = int(data.get('max_results', 10))
    except (TypeError, ValueError):
        max_results = 10
    max_results = max(1, min(max_results, 50))

    try:
        raw_results    = search(query, max_results=50, search_depth='advanced')
        sorted_results = sorted(raw_results, key=lambda x: x.get('score', 0), reverse=True)
        top_results    = sorted_results[:max_results]
    except Exception as e:
        print(f"Search failed: {e}")
        return jsonify({"error": "Search service unavailable"}), 503

    user_id = data.get('user_id', 1)

    if top_results:
        top = top_results[0]
        try:
            item = Item.query.filter_by(url=top['url']).first()
            if not item:
                item = Item(
                    url=top['url'],
                    title=top.get('title', ''),
                    description=top.get('content', '')[:500],
                    domain=_extract_domain(top['url']),
                )
                db.session.add(item)
                db.session.flush()

            interaction = Interaction(
                user_id=user_id,
                query=query,
                item_id=item.id,
                clicked=False,
                saved=False,
                match_score=top.get('score', 0.0),
                timestamp=datetime.utcnow()
            )
            db.session.add(interaction)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            print(f"Failed to log interaction: {e}")

    return jsonify({
        "query":   query,
        "results": top_results,
        "total":   len(top_results)
    }), 200
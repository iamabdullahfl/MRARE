from flask import Blueprint, jsonify, request, current_app
from datetime import datetime
from urllib.parse import urlparse
from groq import Groq
from app import db
from app.models.database import Interaction, Item
from app.services.fetcher import search
from app.services.embedder import embed_query
from app.services.ranker import rank_results

copilot_bp = Blueprint('copilot', __name__)


def _extract_domain(url: str) -> str:
    try:
        return urlparse(url).netloc
    except Exception:
        return ""


@copilot_bp.route('/copilot', methods=['POST'])
def copilot():
    data     = request.get_json(silent=True) or {}
    query    = data.get('query', '').strip()
    user_id  = data.get('user_id')
    history  = data.get('history', [])

    if not query:
        return jsonify({"error": "Query is required"}), 400

    try:
        raw_results  = search(query, search_depth="advanced", max_results=50)
        query_vector = embed_query(query)
        ranked       = rank_results(query_vector, raw_results)[:10]
    except Exception as e:
        print(f"Retrieval failed: {e}")
        return jsonify({"error": "Retrieval service unavailable"}), 503

    context_str = "\n\n".join([
        f"Source {i+1}: {r.get('title', '')}\nURL: {r.get('url', '')}\nContent: {r.get('content', '')}"
        for i, r in enumerate(ranked)
    ])

    user_history = []
    if user_id:
        past = Interaction.query.filter_by(user_id=user_id)\
                                .order_by(Interaction.timestamp.desc())\
                                .limit(5).all()
        user_history = [f"Past Query: {h.query}" for h in past]

    history_str = "\n".join(user_history) or "No previous history."

    system_prompt = (
        "You are MRARE AI Copilot — an intelligent multimodal recommendation assistant. "
        "Answer based only on the context provided. Be concise, conversational, and cite sources. "
        "If context is insufficient, say so honestly.\n\n"
        f"User History:\n{history_str}\n\n"
        f"Live Context:\n{context_str}"
    )

    messages = [
        {"role": "system", "content": system_prompt},
        *history[-6:],
        {"role": "user", "content": query}
    ]

    try:
        client   = Groq(api_key=current_app.config['GROQ_API_KEY'])
        groq_res = client.chat.completions.create(
            model="llama3-70b-8192",
            messages=messages,
            temperature=0.7,
            max_tokens=1000
        )
        answer = groq_res.choices[0].message.content
    except Exception as e:
        print(f"LLM failed: {e}")
        return jsonify({"error": "LLM service unavailable"}), 503

    if user_id:
        try:
            item_id = None
            if ranked:
                top  = ranked[0]
                item = Item.query.filter_by(url=top.get('url', '')).first()
                if not item and top.get('url'):
                    item = Item(
                        url=top['url'],
                        title=top.get('title', ''),
                        description=top.get('content', '')[:500],
                        domain=_extract_domain(top['url']),
                    )
                    db.session.add(item)
                    db.session.flush()
                item_id = item.id if item else None

            interaction = Interaction(
                user_id=user_id,
                query=query,
                item_id=item_id,
                match_score=ranked[0].get('score', 0.0) if ranked else 0.0,
                timestamp=datetime.utcnow()
            )
            db.session.add(interaction)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            print(f"Logging failed: {e}")

    return jsonify({
        "query":    query,
        "response": answer,
        "sources":  ranked
    }), 200
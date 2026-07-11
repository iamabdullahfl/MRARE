from flask import Flask
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
import os

db = SQLAlchemy()
config_map = {
    'development': 'app.config.DevelopmentConfig',
    'production':  'app.config.ProductionConfig'
}
def create_app():
    app = Flask(__name__)
    env = os.getenv('FLASK_ENV', 'development')
    app.config.from_object(config_map[env])
    app.config.from_object('app.config.Config')
    
    CORS(app)
    db.init_app(app)

    from .routes.dashboard import dashboard_bp
    from .routes.recommend import recommendation_bp
    from .routes.copilot import copilot_bp

    app.register_blueprint(dashboard_bp, url_prefix='/api')
    app.register_blueprint(recommendation_bp, url_prefix='/api')
    app.register_blueprint(copilot_bp, url_prefix='/api')

    with app.app_context():
        from app.models.database import User, Interaction, Activity
        db.create_all()

    return app
from datetime import datetime
from app import db

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name= db.Column(db.String(255), nullable=False)
    email= db.Column(db.String(255), unique=True, nullable=False)
    is_pro= db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    interactions = db.relationship('Interaction', backref='user', lazy=True)
    activities   = db.relationship('Activity', backref='user', lazy=True)

class Item(db.Model):
    __tablename__='items'
    
    id = db.Column(db.Integer, primary_key=True)
    source_url = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    image_path=db.Column(db.String(500))
    domain=db.Column(db.String(500))
    title=db.Column(db.String(500))   
    description = db.Column(db.Text())
    interactions = db.relationship('Interaction', backref='item', lazy=True)

class Interaction(db.Model):
    __tablename__ = 'interactions'
    
    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey('items.id'), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    query= db.Column(db.String(500), nullable=False)
    item_url = db.Column(db.String(500))
    clicked = db.Column(db.Boolean, default=False)
    saved = db.Column(db.Boolean, default=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    match_score = db.Column(db.Float, default=0.0)


class Activity(db.Model):
    __tablename__ = 'activities'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    type = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(500))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)


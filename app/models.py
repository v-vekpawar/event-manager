from app import db
from flask_login import UserMixin
from datetime import datetime

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    google_id = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=True)
    profile_pic = db.Column(db.String(500), nullable=True)
    role = db.Column(db.String(20), default='user')  # 'admin' or 'user'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def is_admin(self):
        return self.role == 'admin'

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=True)
    start_date = db.Column(db.DateTime, nullable=True)
    end_date = db.Column(db.DateTime, nullable=True)
    location = db.Column(db.String(255), nullable=True)
    image_url = db.Column(db.String(500), nullable=True)
    source_url = db.Column(db.String(500), unique=True, nullable=False)
    source_name = db.Column(db.String(100), nullable=False)
    last_scraped = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Phase 2 Fields
    status = db.Column(db.String(20), default='new') # new, updated, imported, inactive
    imported_at = db.Column(db.DateTime, nullable=True)
    import_notes = db.Column(db.Text, nullable=True)
    
    # Phase 3 Fields
    category = db.Column(db.String(50), default='General')
    is_featured = db.Column(db.Boolean, default=False)
    
    # Linking import to a user (optional if auto-imported, or manual)
    imported_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'location': self.location,
            'image_url': self.image_url,
            'source_url': self.source_url,
            'source_name': self.source_name,
            'last_scraped': self.last_scraped.isoformat() if self.last_scraped else None,
            'status': self.status,
            'imported_at': self.imported_at.isoformat() if self.imported_at else None,
            'category': self.category,
            'is_featured': self.is_featured
        }

class Lead(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    consent = db.Column(db.Boolean, default=False)
    
    event = db.relationship('Event', backref=db.backref('leads', lazy=True))

class UserInterest(db.Model):
    """Track which events users are interested in"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    interest_type = db.Column(db.String(20), default='interested')  # 'interested' or 'not_interested'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', backref=db.backref('interests', lazy=True))
    event = db.relationship('Event', backref=db.backref('user_interests', lazy=True))
    
    # Unique constraint: one user can only have one interest record per event
    __table_args__ = (db.UniqueConstraint('user_id', 'event_id', name='_user_event_uc'),)

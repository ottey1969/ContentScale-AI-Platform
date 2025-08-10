from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    credits = db.Column(db.Integer, default=15, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_login = db.Column(db.DateTime)
    total_content_generated = db.Column(db.Integer, default=0, nullable=False)
    
    # Relationships
    content_generations = db.relationship('ContentGeneration', backref='user', lazy=True)
    credit_transactions = db.relationship('CreditTransaction', backref='user', lazy=True)

    def __repr__(self):
        return f'<User {self.email}>'

    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'credits': self.credits,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'total_content_generated': self.total_content_generated
        }

class ContentGeneration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    prompt = db.Column(db.Text, nullable=False)
    generated_content = db.Column(db.Text, nullable=False)
    content_type = db.Column(db.String(50), default='blog_post', nullable=False)
    target_keywords = db.Column(db.Text)
    credits_used = db.Column(db.Integer, default=1, nullable=False)
    quality_score = db.Column(db.Float)
    seo_score = db.Column(db.Float)
    word_count = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f'<ContentGeneration {self.id}>'

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'prompt': self.prompt,
            'generated_content': self.generated_content,
            'content_type': self.content_type,
            'target_keywords': self.target_keywords,
            'credits_used': self.credits_used,
            'quality_score': self.quality_score,
            'seo_score': self.seo_score,
            'word_count': self.word_count,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class CreditTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)  # 'grant', 'purchase', 'usage', 'refund'
    amount = db.Column(db.Integer, nullable=False)  # positive for credits added, negative for credits used
    description = db.Column(db.String(255))
    admin_user = db.Column(db.String(100))  # for admin-initiated transactions
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def __repr__(self):
        return f'<CreditTransaction {self.id}>'

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'transaction_type': self.transaction_type,
            'amount': self.amount,
            'description': self.description,
            'admin_user': self.admin_user,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class AdminUser(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    admin_key_hash = db.Column(db.String(255), nullable=False)
    permissions = db.Column(db.String(100), default='full', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_login = db.Column(db.DateTime)
    
    def __repr__(self):
        return f'<AdminUser {self.username}>'

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'permissions': self.permissions,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }


from extensions import db
from flask_login import UserMixin
from datetime import datetime

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    storage_used = db.Column(db.BigInteger, default=0)  # in bytes
    storage_limit = db.Column(db.BigInteger, default=1073741824)  # 1GB default
    plan_id = db.Column(db.Integer, db.ForeignKey('storage_plan.id'), nullable=True)
    plan_start_date = db.Column(db.DateTime, nullable=True)
    plan_end_date = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    is_admin = db.Column(db.Boolean, default=False)
    
    # Relationships
    storage_plan = db.relationship('StoragePlan', backref='users', lazy=True)
    files = db.relationship('File', backref='owner', lazy=True, cascade='all, delete-orphan')
    shared_files = db.relationship('SharedFile', backref='shared_by_user', lazy=True, cascade='all, delete-orphan')
    


    def __repr__(self):
        return f'<User {self.username}>'
    
    def get_storage_usage_mb(self):
        return round(self.storage_used / (1024 * 1024), 2)
    
    def get_storage_limit_mb(self):
        return round(self.storage_limit / (1024 * 1024), 2)
    
    def can_upload(self, file_size):
        return (self.storage_used + file_size) <= self.storage_limit
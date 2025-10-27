from extensions import db
from datetime import datetime

class SharedFile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    share_token = db.Column(db.String(100), unique=True, nullable=False)
    shared_with_email = db.Column(db.String(120))  # Optional: specific user email
    can_download = db.Column(db.Boolean, default=True)
    can_view = db.Column(db.Boolean, default=True)
    expires_at = db.Column(db.DateTime)  # Optional expiry
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    access_count = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    
    # Foreign keys
    file_id = db.Column(db.Integer, db.ForeignKey('file.id'), nullable=False)
    shared_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    def __repr__(self):
        return f'<SharedFile {self.share_token}>'
    
    def is_expired(self):
        if self.expires_at:
            current_utc = datetime.utcnow()
            print(f"DEBUG: SharedFile ID: {self.id}, Expires At: {self.expires_at}, Current UTC: {current_utc}, Expired: {current_utc > self.expires_at}")
            return current_utc > self.expires_at
        print(f"DEBUG: SharedFile ID: {self.id}, No Expiry Set.")
        return False
    
    def is_accessible(self):
        print(f"DEBUG: SharedFile ID: {self.id}, Is Active: {self.is_active}, Is Expired: {self.is_expired()}")
        return self.is_active and not self.is_expired()
    
    def increment_access_count(self):
        self.access_count += 1
        db.session.commit()
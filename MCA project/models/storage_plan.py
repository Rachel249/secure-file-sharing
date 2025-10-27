from extensions import db

class StoragePlan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    price = db.Column(db.Float, nullable=False)
    storage_limit_gb = db.Column(db.Integer, nullable=False) # Storage limit in GB
    duration_days = db.Column(db.Integer, nullable=False) # Duration of the plan in days

    def __repr__(self):
        return f'<StoragePlan {self.name}>'
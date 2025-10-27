from app import app, db
from models.user import User
from werkzeug.security import generate_password_hash

with app.app_context():
    user_to_reset = User.query.filter_by(username='Reeta').first()
    if user_to_reset:
        user_to_reset.password_hash = generate_password_hash('new_password_123') # Set a new password here
        db.session.commit()
        print(f"Password for user '{user_to_reset.username}' has been reset to 'new_password_123'.")
    else:
        print("User 'Reeta' not found.")
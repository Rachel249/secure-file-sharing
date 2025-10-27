#!/usr/bin/env python
"""
Database initialization script for Secure Cloud-Based File Sharing Platform.
This script creates the database tables and sets up necessary directories.
"""

import os
import sys
from app import app, db
from models.user import User
from models.file import File
from models.shared_file import SharedFile
from models.audit_log import AuditLog
from werkzeug.security import generate_password_hash
from datetime import datetime

def init_db():
    """Initialize the database and create tables."""
    with app.app_context():
        # Create database tables
        db.create_all()
        print("✅ Database tables created successfully!")

def create_directories():
    """Create necessary directories for the application."""
    # Create uploads directory if it doesn't exist
    uploads_dir = os.path.join(app.root_path, 'static', 'uploads')
    if not os.path.exists(uploads_dir):
        os.makedirs(uploads_dir)
        print(f"✅ Created uploads directory: {uploads_dir}")
    else:
        print(f"ℹ️ Uploads directory already exists: {uploads_dir}")
    
    # Create user upload directories
    user_uploads = os.path.join(uploads_dir, 'users')
    if not os.path.exists(user_uploads):
        os.makedirs(user_uploads)
        print(f"✅ Created user uploads directory: {user_uploads}")
    else:
        print(f"ℹ️ User uploads directory already exists: {user_uploads}")

def create_admin_user():
    """Create an admin user if it doesn't exist."""
    with app.app_context():
        # Check if admin user exists
        admin = User.query.filter_by(email='admin@example.com').first()
        if admin is None:
            # Create admin user
            admin = User(
                username='admin',
                email='admin@example.com',
                password_hash=generate_password_hash('adminpassword'),
                is_admin=True,
                storage_limit=1024 * 1024 * 1024 * 5,  # 5GB
                created_at=datetime.utcnow()
            )
            db.session.add(admin)
            db.session.commit()
            print("✅ Admin user created successfully!")
            print("   Email: admin@example.com")
            print("   Password: adminpassword")
            print("   ⚠️ Please change this password after first login!")
        else:
            print("ℹ️ Admin user already exists.")

def main():
    """Main function to initialize the application."""
    print("🚀 Initializing Secure Cloud-Based File Sharing Platform...")
    
    try:
        init_db()
        create_directories()
        create_admin_user()
        print("\n✨ Initialization completed successfully!")
        print("🌐 You can now run the application with 'flask run'")
    except Exception as e:
        print(f"\n❌ Error during initialization: {e}", file=sys.stderr)
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
# Secure Cloud-Based File Sharing Platform

A secure web application where users can upload, store, share, and download files securely using cloud storage. Only authorized users can access shared files, and file transfers are encrypted.

## 🔐 Key Features

- **User Authentication**: Login, registration, password hashing
- **File Upload**: Users upload files to cloud or server storage
- **File Sharing**: Share files via secure links or with specific users
- **Access Control**: Only allowed users can download shared files
- **Encryption**: Encrypt files before storing or transferring
- **Logs**: Log file access and downloads for auditing
- **Folder Management**: Users can rename and delete files
- **Storage Limit**: Assign storage quota per user

## 💻 Technology Stack

- **Frontend**: HTML, CSS, JavaScript with Bootstrap 5
- **Backend**: Python + Flask
- **Database**: SQLAlchemy with SQLite (configurable for MySQL/PostgreSQL)
- **Cloud Storage**: Local storage (configurable for AWS S3, Firebase, or Google Cloud)
- **File Encryption**: Python's cryptography module

## 📁 Project Structure

```
secure-file-share/
│
├── app.py                 # Main application entry point
├── config.py              # Configuration settings
├── models.py              # Database models
├── requirements.txt       # Project dependencies
│
├── routes/                # Route handlers
│   ├── auth.py            # Authentication routes
│   ├── files.py           # File management routes
│   └── share.py           # File sharing routes
│
├── utils/                 # Utility functions
│   ├── access_control.py  # Permission checking
│   └── encryption.py      # File encryption/decryption
│
├── static/                # Static assets
│   ├── css/               # CSS stylesheets
│   │   └── style.css      # Main stylesheet
│   ├── js/                # JavaScript files
│   │   └── main.js        # Main JavaScript
│   └── uploads/           # User uploaded files (if using local storage)
│
└── templates/             # HTML templates
    ├── base.html          # Base template
    ├── auth/              # Authentication templates
    │   ├── login.html     # Login page
    │   ├── register.html  # Registration page
    │   └── profile.html   # User profile page
    ├── files/             # File management templates
    │   ├── dashboard.html # User dashboard
    │   └── upload.html    # File upload page
    └── share/             # File sharing templates
        ├── share_file.html       # Share file page
        ├── shared_with_me.html   # Files shared with user
        └── view_shared.html      # View shared file page
```

## 🚀 Installation and Setup

1. Clone the repository

```bash
git clone https://github.com/yourusername/secure-file-share.git
cd secure-file-share
```

2. Create a virtual environment and activate it

```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

3. Install dependencies

```bash
pip install -r requirements.txt
```

4. Set up environment variables (create a .env file)

```
FLASK_APP=app.py
FLASK_ENV=development
SECRET_KEY=your_secret_key_here
DATABASE_URI=sqlite:///secure_file_share.db
```

5. Initialize the database

```bash
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

6. Run the application

```bash
flask run
```

7. Access the application at http://localhost:5000

## 🔑 Security Features

- **Password Security**: Passwords are hashed using bcrypt
- **File Encryption**: Files can be encrypted using Fernet symmetric encryption
- **Access Control**: Permissions are checked before file access
- **CSRF Protection**: All forms are protected against CSRF attacks
- **SQL Injection Protection**: Using SQLAlchemy ORM for database queries
- **Session Security**: Secure session cookies with HTTPOnly flag

## 📦 Future Enhancements

- Two-Factor Authentication
- Virus scanning before upload
- File versioning
- Mobile app version
- Advanced admin dashboard
- Integration with more cloud storage providers

## 📜 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 👥 Contributors

- Your Name - Initial work
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, abort, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from models.file import File
from models.user import User
from models.audit_log import AuditLog
from extensions import db
from cryptography.fernet import Fernet
import os
import uuid
from datetime import datetime
import mimetypes
from flask_wtf.csrf import generate_csrf
from flask_sqlalchemy import SQLAlchemy

files_bp = Blueprint('files', __name__)

# Helper functions
def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'zip', 'rar'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def encrypt_file(file_path, key):
    """Encrypt a file using Fernet symmetric encryption"""
    cipher_suite = Fernet(key)
    with open(file_path, 'rb') as file:
        file_data = file.read()
    encrypted_data = cipher_suite.encrypt(file_data)
    with open(file_path, 'wb') as file:
        file.write(encrypted_data)

def decrypt_file(file_path, key):
    """Decrypt a file using Fernet symmetric encryption"""
    cipher_suite = Fernet(key)
    with open(file_path, 'rb') as file:
        encrypted_data = file.read()
    decrypted_data = cipher_suite.decrypt(encrypted_data)
    return decrypted_data

@files_bp.route('/dashboard')
@login_required
def dashboard():
    page = request.args.get('page', 1, type=int)
    per_page = 10  # Number of files per page

    files_query = File.query.filter_by(user_id=current_user.id).order_by(File.upload_date.desc())
    pagination = files_query.paginate(page=page, per_page=per_page, error_out=False)
    files = pagination.items

    storage_used = current_user.get_storage_usage_mb()
    storage_limit = current_user.get_storage_limit_mb()
    storage_percent = (current_user.storage_used / current_user.storage_limit) * 100 if current_user.storage_limit > 0 else 0

    storage_used_formatted = f"{storage_used:.2f} MB"
    storage_limit_formatted = f"{storage_limit:.2f} MB"

    # Placeholder for shared_count and shared_with_me_count, as they are not defined in the provided code
    shared_count = 0
    shared_with_me_count = 0

    return render_template('files/dashboard.html', files=files, storage_used=storage_used_formatted, 
                           storage_limit=storage_limit_formatted, storage_percent=storage_percent, 
                           shared_count=shared_count, shared_with_me_count=shared_with_me_count, 
                           pagination=pagination)

@files_bp.route('/upload', methods=['GET', 'POST'])
@login_required
def upload_file():
    if request.method == 'POST':
        # Check if the post request has the file part
        if 'file' not in request.files:
            flash('No file part', 'danger')
            return redirect(request.url)
            
        file = request.files['file']
        
        # If user does not select file, browser also
        # submit an empty part without filename
        if file.filename == '':
            flash('No selected file', 'danger')
            return redirect(request.url)
            
        if file and allowed_file(file.filename):
            # Check file size
            file_size = 0
            file.seek(0, os.SEEK_END)
            file_size = file.tell()
            file.seek(0)
            
            # Check if user has enough storage
            if not current_user.can_upload(file_size):
                flash('Not enough storage space. Please free up some space or upgrade your plan.', 'danger')
                return redirect(url_for('files.dashboard'))
            
            # Generate unique filename
            original_filename = secure_filename(file.filename)
            filename = str(uuid.uuid4()) + os.path.splitext(original_filename)[1]
            
            # Create user directory if it doesn't exist
            user_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], str(current_user.id))
            os.makedirs(user_dir, exist_ok=True)
            
            file_path = os.path.join(user_dir, filename)
            file.save(file_path)
            
            # Encrypt file
            encrypt_file(file_path, current_app.config['ENCRYPTION_KEY'])
            
            # Save file info to database
            mime_type = mimetypes.guess_type(original_filename)[0] or 'application/octet-stream'
            new_file = File(
                filename=filename,
                original_filename=original_filename,
                file_path=file_path,
                file_size=file_size,
                mime_type=mime_type,
                is_encrypted=False,
                user_id=current_user.id
            )
            
            # Update user storage usage
            current_user.storage_used += file_size
            
            # Log file upload
            log = AuditLog(
                user_id=current_user.id,
                file_id=new_file.id,
                action='file_upload',
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string,
                details=f"Filename: {original_filename}, Size: {file_size} bytes"
            )
            
            try:
                db.session.add(new_file)
                db.session.add(log)
                db.session.commit()
                flash('File uploaded successfully!', 'success')
            except Exception as e:
                db.session.rollback()
                # Delete the file if database operation fails
                if os.path.exists(file_path):
                    os.remove(file_path)
                flash('An error occurred while uploading the file.', 'danger')
                print(f"File upload error: {str(e)}")
                
            return redirect(url_for('files.dashboard'))
        else:
            flash('File type not allowed', 'danger')
            return redirect(request.url)
            
    # Calculate and pass storage info for the upload page
    used_mb = current_user.get_storage_usage_mb() if hasattr(current_user, 'get_storage_usage_mb') else round((current_user.storage_used or 0) / (1024 * 1024), 2)
    limit_mb = current_user.get_storage_limit_mb() if hasattr(current_user, 'get_storage_limit_mb') else round((current_user.storage_limit or 0) / (1024 * 1024), 2)
    storage_percent = 0
    try:
        storage_percent = round((used_mb / limit_mb) * 100, 2) if limit_mb else 0
    except Exception:
        storage_percent = 0
    max_size_mb = int((current_app.config.get('MAX_CONTENT_LENGTH', 0) or 0) / (1024 * 1024))

    return render_template(
        'files/upload.html',
        storage_used=f"{used_mb} MB",
        storage_limit=f"{limit_mb} MB",
        storage_percent=storage_percent,
        max_file_size=f"{max_size_mb} MB"
    )

@files_bp.route('/download/<int:file_id>')
@login_required
def download_file(file_id):
    file = File.query.get_or_404(file_id)
    
    # Check if user owns the file or has access through sharing
    if file.user_id != current_user.id:
        # Check if file is shared with this user
        shared_file = SharedFile.query.filter_by(
            file_id=file.id,
            shared_with_email=current_user.email,
            can_download=True,
            is_active=True
        ).first()
        
        if not shared_file or shared_file.is_expired():
            abort(403)  # Forbidden
    
    # Log file download
    log = AuditLog(
        user_id=current_user.id,
        file_id=file.id,
        action='file_download',
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string
    )
    db.session.add(log)
    
    # Update file access info
    file.increment_download_count()
    
    # Decrypt file for download
    if file.is_encrypted:
        decrypted_data = decrypt_file(file.file_path, current_app.config['ENCRYPTION_KEY'])
        return send_file(
            io.BytesIO(decrypted_data),
            mimetype=file.mime_type,
            as_attachment=True,
            download_name=file.original_filename
        )
    else:
        return send_file(
            file.file_path,
            mimetype=file.mime_type,
            as_attachment=True,
            download_name=file.original_filename
        )

@files_bp.route('/delete/<int:file_id>', methods=['POST'])
@login_required
def delete_file(file_id):
    file = File.query.get_or_404(file_id)
    
    # Check if user owns the file
    if file.user_id != current_user.id:
        abort(403)  # Forbidden
    
    # Get file size for storage calculation
    file_size = file.file_size
    
    # Delete physical file
    if os.path.exists(file.file_path):
        os.remove(file.file_path)
    
    # Log file deletion
    log = AuditLog(
        user_id=current_user.id,
        action='file_delete',
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
        details=f"Filename: {file.original_filename}, Size: {file_size} bytes"
    )
    
    try:
        # Update user storage usage
        current_user.storage_used -= file_size
        if current_user.storage_used < 0:
            current_user.storage_used = 0
            
        # Delete file record
        db.session.delete(file)
        db.session.add(log)
        db.session.commit()
        flash('File deleted successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('An error occurred while deleting the file.', 'danger')
        print(f"File deletion error: {str(e)}")
    
    return redirect(url_for('files.dashboard'))

@files_bp.route('/rename/<int:file_id>', methods=['POST'])
@login_required
def rename_file(file_id):
    file = File.query.get_or_404(file_id)
    
    # Check if user owns the file
    if file.user_id != current_user.id:
        abort(403)  # Forbidden
    
    new_filename = request.form.get('new_filename')
    if not new_filename:
        flash('Filename cannot be empty.', 'danger')
        return redirect(url_for('files.dashboard'))
    
    # Secure the filename
    new_filename = secure_filename(new_filename)
    
    # Add original extension if not provided
    if '.' not in new_filename and '.' in file.original_filename:
        new_filename += os.path.splitext(file.original_filename)[1]

    # Get the directory of the current file
    file_dir = os.path.dirname(file.file_path)
    # Generate a new unique filename (UUID-based) with the new extension
    new_uuid_filename = str(uuid.uuid4()) + os.path.splitext(new_filename)[1]
    new_file_path = os.path.join(file_dir, new_uuid_filename)

    # Log file rename
    log = AuditLog(
        user_id=current_user.id,
        file_id=file.id,
        action='file_rename',
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
        details=f"Old name: {file.original_filename}, New name: {new_filename}"
    )

    try:
        # Rename the physical file
        os.rename(file.file_path, new_file_path)

        # Update file information in the database
        file.original_filename = new_filename
        file.filename = new_uuid_filename  # Update the UUID-based filename
        file.file_path = new_file_path      # Update the file path
        db.session.add(log)
        db.session.commit()
        flash('File renamed successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('An error occurred while renaming the file.', 'danger')
        print(f"File rename error: {str(e)}")
    
    return redirect(url_for('files.dashboard'))
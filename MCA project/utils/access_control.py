from functools import wraps
from flask import abort, request, current_app
from flask_login import current_user
from models.file import File
from models.shared_file import SharedFile
from models.user import User
from models.audit_log import AuditLog
from extensions import db
from datetime import datetime

def check_file_access(file_id, require_ownership=False, require_download=False):
    """
    Check if the current user has access to a file.
    
    Args:
        file_id: The ID of the file to check access for
        require_ownership: If True, only the file owner can access
        require_download: If True, check for download permission (for shared files)
        
    Returns:
        The File object if access is granted, otherwise aborts with 403
    """
    file = File.query.get_or_404(file_id)
    
    # If user owns the file, they have full access
    if file.user_id == current_user.id:
        return file
        
    # If ownership is required and user is not the owner, deny access
    if require_ownership:
        abort(403)  # Forbidden
    
    # Check if file is shared with this user
    shared_file = SharedFile.query.filter_by(
        file_id=file.id,
        shared_with_email=current_user.email,
        is_active=True
    ).first()
    
    # Check if share exists and is not expired
    if not shared_file or shared_file.is_expired():
        abort(403)  # Forbidden
    
    # Check download permission if required
    if require_download and not shared_file.can_download:
        abort(403)  # Forbidden
        
    # Check view permission
    if not shared_file.can_view:
        abort(403)  # Forbidden
    
    # Log access
    log = AuditLog(
        user_id=current_user.id,
        file_id=file.id,
        action='file_access',
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string
    )
    db.session.add(log)
    db.session.commit()
    
    return file

def file_owner_required(f):
    """
    Decorator to ensure only the file owner can access a route.
    """
    @wraps(f)
    def decorated_function(file_id, *args, **kwargs):
        file = File.query.get_or_404(file_id)
        if file.user_id != current_user.id:
            abort(403)  # Forbidden
        return f(file_id, *args, **kwargs)
    return decorated_function

def check_storage_quota(file_size):
    """
    Check if user has enough storage quota for a file upload.
    
    Args:
        file_size: Size of the file to upload in bytes
        
    Returns:
        True if user has enough quota, False otherwise
    """
    return current_user.can_upload(file_size)

def log_activity(user_id, file_id, action, details=None):
    """
    Log user activity for auditing purposes.
    
    Args:
        user_id: ID of the user performing the action
        file_id: ID of the file being accessed (optional)
        action: Type of action being performed
        details: Additional details about the action
    """
    log = AuditLog(
        user_id=user_id,
        file_id=file_id,
        action=action,
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
        details=details
    )
    db.session.add(log)
    db.session.commit()
    
    return True

def admin_required(f):
    """
    Decorator to ensure only admin users can access a route.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)  # Forbidden
        return f(*args, **kwargs)
    return decorated_function
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, current_app, jsonify
from flask_login import login_required, current_user
from models.file import File
from models.shared_file import SharedFile
from models.user import User
from models.audit_log import AuditLog
from extensions import db
import secrets
from datetime import datetime, timedelta
import os
from sqlalchemy import or_
from forms import ShareFileForm, ShareLinkForm

share_bp = Blueprint('share', __name__)

@share_bp.route('/shared-with-me')
@login_required
def shared_with_me():
    # Find files shared with current user
    shared_files = SharedFile.query.filter_by(
        shared_with_email=current_user.email,
        is_active=True
    ).join(File).filter(or_(
        SharedFile.expires_at.is_(None),
        SharedFile.expires_at > datetime.utcnow()
    )).all()
    
    return render_template('share/shared_with_me.html', shared_files=shared_files)

@share_bp.route('/my-shared-files')
@login_required
def my_shared_files():
    # Find files that current user has shared with others
    shared_files = SharedFile.query.filter_by(
        shared_by=current_user.id,
        is_active=True
    ).options(db.joinedload(SharedFile.file)).all()
    
    try:
        return render_template('share/my_shared_files.html', shared_files=shared_files)
    except Exception as e:
        current_app.logger.error(f"Error rendering my_shared_files.html: {e}")
        flash("An error occurred while loading your shared files.", "danger")
        return redirect(url_for('main.dashboard'))

@share_bp.route('/share/<int:file_id>', methods=['GET', 'POST'])
@login_required
def share_file(file_id):
    file = File.query.get_or_404(file_id)
    user_form = ShareFileForm()
    link_form = ShareLinkForm()



    # Check if user owns the file
    if file.user_id != current_user.id:
        abort(403)  # Forbidden

    if user_form.validate_on_submit() and user_form.submit_user_share.data:
        email = user_form.email.data
        expiry_days = user_form.expiry_days.data
        can_download = user_form.can_download.data
        can_view = user_form.can_view.data

        # Validate email
        if not email:
            flash('Email address is required.', 'danger')
            return redirect(url_for('share.share_file', file_id=file_id))

        # Check if user exists
        user_exists = User.query.filter_by(email=email).first() is not None

        # Generate share token
        share_token = secrets.token_urlsafe(32)

        # Calculate expiry date if provided
        expires_at = None
        if expiry_days:
            expires_at = datetime.utcnow() + timedelta(days=expiry_days)

        # Create shared file record
        shared_file = SharedFile(
            file_id=file.id,
            shared_by=current_user.id,
            shared_with_email=email,
            share_token=share_token,
            can_download=can_download,
            can_view=can_view,
            expires_at=expires_at,
            is_active=True
        )

        # Log file sharing
        log = AuditLog(
            user_id=current_user.id,
            file_id=file.id,
            action='file_share',
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            details=f"Shared with: {email}, Can download: {can_download}, Can view: {can_view}, Expires: {expires_at}"
        )

        try:
            db.session.add(shared_file)
            db.session.add(log)
            db.session.commit()

            # Generate share URL
            share_url = url_for('share.access_shared_file', token=share_token, _external=True)

            flash(f'File shared successfully! Share link: {share_url}', 'success')

            # TODO: Send email notification to recipient

            return redirect(url_for('share.my_shared_files'))
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while sharing the file.', 'danger')
            print(f"File sharing error: {str(e)}")
    
    if link_form.validate_on_submit() and link_form.submit_link_share.data:
        expiry_days = link_form.expiry_days.data
        can_download = link_form.can_download.data
        can_view = link_form.can_view.data

        # Generate share token
        share_token = secrets.token_urlsafe(32)

        # Calculate expiry date if provided
        expires_at = None
        if expiry_days and expiry_days.isdigit():
            expires_at = datetime.utcnow() + timedelta(days=int(expiry_days))

        # Create shared file record for link sharing
        shared_file = SharedFile(
            file_id=file.id,
            shared_by=current_user.id,
            shared_with_email=None,  # No specific recipient for link sharing
            share_token=share_token,
            can_download=can_download,
            can_view=can_view,
            expires_at=expires_at,
            is_active=True
        )

        # Log file sharing
        log = AuditLog(
            user_id=current_user.id,
            file_id=file.id,
            action='file_share_link',
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string,
            details=f"Shared via link, Can download: {can_download}, Can view: {can_view}, Expires: {expires_at}"
        )

        try:
            db.session.add(shared_file)
            db.session.add(log)
            db.session.commit()

            # Generate share URL
            share_url = url_for('share.access_shared_file', token=share_token, _external=True)

            flash(f'File shared successfully via link! Share link: {share_url}', 'success')

            return redirect(url_for('share.my_shared_files'))
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while sharing the file via link.', 'danger')
            print(f"File link sharing error: {str(e)}")

    return render_template('share/share_file.html', file=file, user_form=user_form, link_form=link_form)

@share_bp.route('/access/<token>')
@share_bp.route('/view/<token>')
def access_shared_file(token):
    shared_file = SharedFile.query.filter_by(share_token=token).first_or_404()
    
    is_file_accessible = shared_file.is_accessible()
    print(f"DEBUG: In access_shared_file for token {token}, is_accessible: {is_file_accessible}")

    # Check if share is active and not expired
    if not is_file_accessible:
        flash('This shared file is not available or has expired.', 'danger')
        return render_template('share/view_shared.html', shared_file=shared_file, file=None, is_intended_recipient=False)

    file = File.query.get_or_404(shared_file.file_id)
    print(f"DEBUG: In access_shared_file, File object retrieved: {file is not None}, File ID: {file.id if file else 'None'}")
    print(f"DEBUG: Before rendering template, file object is: {file is not None}")
    
    # Log access
    shared_file.increment_access_count()
    
    log = AuditLog(
        user_id=current_user.id if current_user.is_authenticated else None,
        file_id=file.id,
        action='shared_file_access',
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
        details=f"Share token: {token}"
    )
    db.session.add(log)
    db.session.commit()
    
    # If user is logged in and is the intended recipient, show file details
    is_intended_recipient = current_user.is_authenticated and current_user.email == shared_file.shared_with_email
    
    return render_template('share/view_shared.html', 
                           file=file, 
                           shared_file=shared_file,
                           is_intended_recipient=is_intended_recipient)

@share_bp.route('/download/<token>')
def download_shared_file(token):
    # Find the shared file by token
    shared_file = SharedFile.query.filter_by(share_token=token).first_or_404()
    
    # Check if share is active, not expired, and allows downloads
    if not shared_file.is_accessible() or not shared_file.can_download:
        abort(403)  # Forbidden
    
    # Get the actual file
    file = File.query.get_or_404(shared_file.file_id)
    
    # Check if the current user is the intended recipient (if email-specific share)
    if shared_file.shared_with_email and current_user.is_authenticated:
        if current_user.email != shared_file.shared_with_email:
            abort(403)  # Forbidden
    
    # Log download
    log = AuditLog(
        user_id=current_user.id if current_user.is_authenticated else None,
        file_id=file.id,
        action='shared_file_download',
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string,
        details=f"Share token: {token}"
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

@share_bp.route('/revoke_share/<int:share_id>', methods=['POST'])
@login_required
def revoke_share(share_id):
    share = SharedFile.query.get_or_404(share_id)
    if share.shared_by != current_user.id:
        flash('You do not have permission to revoke this share.', 'danger')
        return redirect(url_for('share.my_shared_files'))

    db.session.delete(share)
    db.session.commit()
    flash('Share successfully revoked.', 'success')
    return redirect(url_for('share.my_shared_files'))
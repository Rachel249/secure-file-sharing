from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models.user import User
from models.audit_log import AuditLog
from models.storage_plan import StoragePlan
from extensions import db
from forms import ProfileForm, DeleteAccountForm

import re
from datetime import datetime

auth_bp = Blueprint('auth', __name__)

# Email validation regex
email_regex = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('files.dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # Form validation
        error = None
        if not username or not email or not password or not confirm_password:
            error = 'All fields are required.'
        elif len(username) < 3:
            error = 'Username must be at least 3 characters long.'
        elif not email_regex.match(email):
            error = 'Please enter a valid email address.'
        elif len(password) < 8:
            error = 'Password must be at least 8 characters long.'
        elif password != confirm_password:
            error = 'Passwords do not match.'
        elif User.query.filter_by(username=username).first():
            error = 'Username already exists.'
        elif User.query.filter_by(email=email).first():
            error = 'Email already registered.'
            
        if error:
            flash(error, 'danger')
            return render_template('auth/register.html')
            
        # Create new user
        new_user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password)
        )
        
        try:
            db.session.add(new_user)
            db.session.commit()
            
            # Log the registration
            log = AuditLog(
                user_id=new_user.id,
                action='user_register',
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string
            )
            db.session.add(log)
            db.session.commit()
            
            flash('Registration successful! You can now log in.', 'success')
            return redirect(url_for('auth.login'))
        except Exception as e:
            db.session.rollback()
            flash('An error occurred during registration. Please try again.', 'danger')
            print(f"Registration error: {str(e)}")
    
    return render_template('auth/register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('files.dashboard'))
        
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        remember = True if request.form.get('remember') else False
        
        if not email or not password:
            flash('Please enter both email and password.', 'danger')
            return render_template('auth/login.html')
            
        user = User.query.filter_by(email=email).first()
        
        if not user or not check_password_hash(user.password_hash, password):
            flash('Invalid email or password. Please try again.', 'danger')
            
            # Log failed login attempt
            log = AuditLog(
                user_id=user.id if user else None,
                action='login_failed',
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string,
                details=f"Email: {email}"
            )
            db.session.add(log)
            db.session.commit()
            
            return render_template('auth/login.html')
            
        if not user.is_active:
            flash('Your account has been deactivated. Please contact support.', 'danger')
            return render_template('auth/login.html')
            
        # Log successful login
        log = AuditLog(
            user_id=user.id,
            action='login_success',
            ip_address=request.remote_addr,
            user_agent=request.user_agent.string
        )
        db.session.add(log)
        db.session.commit()
        
        # Login user
        login_user(user, remember=remember)
        flash(f'Welcome back, {user.username}!', 'success')
        
        # Redirect to the page user was trying to access or dashboard
        next_page = request.args.get('next')
        if next_page and next_page.startswith('/'):
            return redirect(next_page)
        return redirect(url_for('files.dashboard'))
        
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    # Log logout
    log = AuditLog(
        user_id=current_user.id,
        action='logout',
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string
    )
    db.session.add(log)
    db.session.commit()
    
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/profile')
@login_required
def profile():
    profile_form = ProfileForm()
    delete_account_form = DeleteAccountForm()

    used_mb = current_user.get_storage_usage_mb() if hasattr(current_user, 'get_storage_usage_mb') else round((current_user.storage_used or 0) / (1024 * 1024), 2)
    limit_mb = current_user.get_storage_limit_mb() if hasattr(current_user, 'get_storage_limit_mb') else round((current_user.storage_limit or 0) / (1024 * 1024), 2)
    storage_percent = 0
    try:
        storage_percent = round((used_mb / limit_mb) * 100, 2) if limit_mb else 0
    except Exception:
        storage_percent = 0
    return render_template(
        'auth/profile.html',
        profile_form=profile_form,
        delete_account_form=delete_account_form,
        storage_used=f"{used_mb} MB",
        storage_limit=f"{limit_mb} MB",
        storage_percent=storage_percent
    )



@auth_bp.route('/storage-plans')
@login_required
def storage_plans():
    plans = StoragePlan.query.order_by(StoragePlan.price).all()
    return render_template('auth/storage_plans.html', plans=plans)

@auth_bp.route('/profile/update', methods=['POST'])
@login_required
def update_profile():
    profile_form = ProfileForm()
    if profile_form.validate_on_submit():
        if profile_form.username.data and profile_form.username.data != current_user.username:
            if User.query.filter_by(username=profile_form.username.data).first():
                flash('Username already exists.', 'danger')
                return redirect(url_for('auth.profile'))
            current_user.username = profile_form.username.data

        if profile_form.email.data and profile_form.email.data != current_user.email:
            if User.query.filter_by(email=profile_form.email.data).first():
                flash('Email already registered.', 'danger')
                return redirect(url_for('auth.profile'))
            current_user.email = profile_form.email.data

        if profile_form.current_password.data and profile_form.new_password.data and profile_form.confirm_password.data:
            if not check_password_hash(current_user.password_hash, profile_form.current_password.data):
                flash('Current password is incorrect.', 'danger')
                return redirect(url_for('auth.profile'))
            if profile_form.new_password.data != profile_form.confirm_password.data:
                flash('New passwords do not match.', 'danger')
                return redirect(url_for('auth.profile'))
            current_user.password_hash = generate_password_hash(profile_form.new_password.data)
            log = AuditLog(
                user_id=current_user.id,
                action='password_change',
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string
            )
            db.session.add(log)

        try:
            db.session.commit()
            flash('Profile updated successfully.', 'success')
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while updating your profile.', 'danger')
            print(f"Profile update error: {str(e)}")
    else:
        for field, errors in profile_form.errors.items():
            for error in errors:
                flash(f"Error in {getattr(profile_form, field).label.text}: {error}", 'danger')

    return redirect(url_for('auth.profile'))

@auth_bp.route('/delete_account', methods=['POST'])
@login_required
def delete_account():
    delete_account_form = DeleteAccountForm()
    if delete_account_form.validate_on_submit():
        password = delete_account_form.password.data
        if check_password_hash(current_user.password_hash, password):
            try:
                # Log account deletion attempt
                log = AuditLog(
                    user_id=current_user.id,
                    action='account_deletion_attempt',
                    ip_address=request.remote_addr,
                    user_agent=request.user_agent.string
                )
                db.session.add(log)
                db.session.commit()

                # Delete user's files
                for file in current_user.files:
                    # Implement actual file deletion from storage here if necessary
                    db.session.delete(file)

                db.session.delete(current_user)
                db.session.commit()
                logout_user()
                flash('Your account has been deleted successfully.', 'info')
                return redirect(url_for('auth.register'))
            except Exception as e:
                db.session.rollback()
                flash('An error occurred during account deletion. Please try again.', 'danger')
                print(f"Account deletion error: {str(e)}")
        else:
            flash('Incorrect password. Please try again.', 'danger')
    else:
        for field, errors in delete_account_form.errors.items():
            for error in errors:
                flash(f"Error in {getattr(delete_account_form, field).label.text}: {error}", 'danger')

    return redirect(url_for('auth.profile'))
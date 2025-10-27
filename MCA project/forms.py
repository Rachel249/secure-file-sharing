from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, BooleanField, IntegerField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, ValidationError
from flask_wtf.file import FileField, FileRequired
from models.user import User

class ProfileForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField('Email Address', validators=[DataRequired(), Email()])
    current_password = PasswordField('Current Password', validators=[Optional()])
    new_password = PasswordField('New Password', validators=[Optional(), Length(min=8)])
    confirm_password = PasswordField('Confirm New Password', validators=[EqualTo('new_password', message='Passwords must match')])
    submit = SubmitField('Save Changes')

class DeleteAccountForm(FlaskForm):
    password = PasswordField('Password', validators=[DataRequired()])
    confirm_delete = SubmitField('Delete Account')

class ShareFileForm(FlaskForm):
    email = StringField('Recipient Email', validators=[DataRequired(), Email()])
    expiry_days = IntegerField('Expiry Days', validators=[Optional()])
    can_download = BooleanField('Allow Download', default=True)
    can_view = BooleanField('Allow View', default=True)
    submit_user_share = SubmitField('Share with User')

class ShareLinkForm(FlaskForm):
    expiry_days = IntegerField('Expiry Days', validators=[Optional()])
    can_download = BooleanField('Allow Download', default=True)
    can_view = BooleanField('Allow View', default=True)
    submit_link_share = SubmitField('Generate Shareable Link')

class UploadFileForm(FlaskForm):
    file = FileField('Upload File', validators=[FileRequired()])
    description = StringField('Description', validators=[Optional(), Length(max=200)])
    is_encrypted = BooleanField('Encrypt File', default=False)
    submit = SubmitField('Upload')

class RenameFileForm(FlaskForm):
    new_filename = StringField('New Filename', validators=[DataRequired(), Length(min=1, max=100)])
    submit = SubmitField('Rename')

class CreateFolderForm(FlaskForm):
    folder_name = StringField('Folder Name', validators=[DataRequired(), Length(min=1, max=100)])
    submit = SubmitField('Create Folder')

class SetEncryptionKeyForm(FlaskForm):
    encryption_key = PasswordField('Encryption Key', validators=[DataRequired(), Length(min=8)])
    confirm_encryption_key = PasswordField('Confirm Encryption Key', validators=[DataRequired(), EqualTo('encryption_key', message='Keys must match')])
    submit = SubmitField('Set Key')

class DecryptFileForm(FlaskForm):
    encryption_key = PasswordField('Encryption Key', validators=[DataRequired()])
    submit = SubmitField('Decrypt')

class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Current Password', validators=[DataRequired()])
    new_password = PasswordField('New Password', validators=[DataRequired(), Length(min=6)])
    confirm_new_password = PasswordField('Confirm New Password', validators=[DataRequired(), EqualTo('new_password', message='Passwords must match')])
    submit = SubmitField('Change Password')
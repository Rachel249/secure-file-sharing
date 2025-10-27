from cryptography.fernet import Fernet
import os
import base64
import hashlib
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from flask import current_app

def generate_key():
    """
    Generate a new Fernet encryption key.
    
    Returns:
        bytes: A URL-safe base64-encoded 32-byte key
    """
    return Fernet.generate_key()

def derive_key_from_password(password, salt=None):
    """
    Derive a Fernet-compatible key from a password using PBKDF2.
    
    Args:
        password (str): The password to derive the key from
        salt (bytes, optional): Salt for key derivation. If None, a new salt is generated.
        
    Returns:
        tuple: (key, salt) where key is the derived key and salt is the salt used
    """
    if salt is None:
        salt = os.urandom(16)
    
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
    )
    
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key, salt

def encrypt_file(file_path, key=None):
    """
    Encrypt a file using Fernet symmetric encryption.
    
    Args:
        file_path (str): Path to the file to encrypt
        key (bytes, optional): Encryption key. If None, use the app's default key.
        
    Returns:
        bool: True if encryption was successful
    """
    if key is None:
        key = current_app.config['ENCRYPTION_KEY']
    
    cipher_suite = Fernet(key)
    
    try:
        with open(file_path, 'rb') as file:
            file_data = file.read()
        
        encrypted_data = cipher_suite.encrypt(file_data)
        
        with open(file_path, 'wb') as file:
            file.write(encrypted_data)
            
        return True
    except Exception as e:
        print(f"Encryption error: {str(e)}")
        return False

def decrypt_file(file_path, key=None):
    """
    Decrypt a file using Fernet symmetric encryption.
    
    Args:
        file_path (str): Path to the file to decrypt
        key (bytes, optional): Decryption key. If None, use the app's default key.
        
    Returns:
        bytes: Decrypted file data if successful, None otherwise
    """
    if key is None:
        key = current_app.config['ENCRYPTION_KEY']
    
    cipher_suite = Fernet(key)
    
    try:
        with open(file_path, 'rb') as file:
            encrypted_data = file.read()
        
        decrypted_data = cipher_suite.decrypt(encrypted_data)
        return decrypted_data
    except Exception as e:
        print(f"Decryption error: {str(e)}")
        return None

def decrypt_file_to_path(encrypted_file_path, output_file_path, key=None):
    """
    Decrypt a file and save it to a new location.
    
    Args:
        encrypted_file_path (str): Path to the encrypted file
        output_file_path (str): Path to save the decrypted file
        key (bytes, optional): Decryption key. If None, use the app's default key.
        
    Returns:
        bool: True if decryption was successful
    """
    decrypted_data = decrypt_file(encrypted_file_path, key)
    
    if decrypted_data is None:
        return False
    
    try:
        with open(output_file_path, 'wb') as file:
            file.write(decrypted_data)
        return True
    except Exception as e:
        print(f"Error writing decrypted file: {str(e)}")
        return False

def encrypt_string(text, key=None):
    """
    Encrypt a string using Fernet symmetric encryption.
    
    Args:
        text (str): Text to encrypt
        key (bytes, optional): Encryption key. If None, use the app's default key.
        
    Returns:
        str: Base64-encoded encrypted string
    """
    if key is None:
        key = current_app.config['ENCRYPTION_KEY']
    
    cipher_suite = Fernet(key)
    encrypted_data = cipher_suite.encrypt(text.encode())
    return encrypted_data.decode()

def decrypt_string(encrypted_text, key=None):
    """
    Decrypt a string using Fernet symmetric encryption.
    
    Args:
        encrypted_text (str): Base64-encoded encrypted string
        key (bytes, optional): Decryption key. If None, use the app's default key.
        
    Returns:
        str: Decrypted string
    """
    if key is None:
        key = current_app.config['ENCRYPTION_KEY']
    
    cipher_suite = Fernet(key)
    decrypted_data = cipher_suite.decrypt(encrypted_text.encode())
    return decrypted_data.decode()
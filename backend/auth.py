
import os
import json
import hmac
import hashlib
import secrets
import base64
import time

from dotenv import load_dotenv
from .database import get_connection

# Load environment variables from .env
load_dotenv()

SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "development-secret-change-before-deployment"
)


# -----------------------------
# Password Hashing
# -----------------------------

def hash_password(password):
    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        200000
    ).hex()

    return f"{salt}${password_hash}"


def verify_password(password, stored_hash):
    try:
        salt, original_hash = stored_hash.split("$")

        new_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            200000
        ).hex()

        return hmac.compare_digest(new_hash, original_hash)

    except (ValueError, AttributeError):
        return False


# -----------------------------
# Token Functions
# -----------------------------

def encode_part(data):
    return base64.urlsafe_b64encode(
        data
    ).decode("utf-8").rstrip("=")


def create_access_token(user_id, email):
    payload = {
        "user_id": user_id,
        "email": email,
        "exp": int(time.time()) + 3600
    }

    header = {"alg": "HS256", "typ": "JWT"}

    header_encoded = encode_part(
        json.dumps(header).encode("utf-8")
    )

    payload_encoded = encode_part(
        json.dumps(payload).encode("utf-8")
    )

    message = f"{header_encoded}.{payload_encoded}"

    signature = hmac.new(
        SECRET_KEY.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256
    ).digest()

    signature_encoded = encode_part(signature)

    return f"{message}.{signature_encoded}"


def decode_part(value):
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def verify_access_token(token):
    try:
        header, payload, signature = token.split(".")

        message = f"{header}.{payload}"

        expected_signature = hmac.new(
            SECRET_KEY.encode("utf-8"),
            message.encode("utf-8"),
            hashlib.sha256
        ).digest()

        actual_signature = decode_part(signature)

        if not hmac.compare_digest(
            expected_signature,
            actual_signature
        ):
            return None

        data = json.loads(decode_part(payload))

        if data.get("exp", 0) < time.time():
            return None

        return data

    except Exception:
        return None


# -----------------------------
# User Registration
# -----------------------------

def register_user(username, email, password):
    username = username.strip()
    email = email.strip().lower()

    if len(username) < 3:
        return {
            "success": False,
            "message": "Username must contain at least 3 characters."
        }

    if len(password) < 8:
        return {
            "success": False,
            "message": "Password must contain at least 8 characters."
        }

    conn = get_connection()

    try:
        existing = conn.execute(
            "SELECT id FROM users WHERE username=? OR email=?",
            (username, email)
        ).fetchone()

        if existing:
            return {
                "success": False,
                "message": "Username or email already exists."
            }

        password_hash = hash_password(password)

        conn.execute(
            """
            INSERT INTO users (username, email, password_hash)
            VALUES (?, ?, ?)
            """,
            (username, email, password_hash)
        )

        conn.commit()

        return {
            "success": True,
            "message": "Registration successful!"
        }

    finally:
        conn.close()


# -----------------------------
# User Login
# -----------------------------

def login_user(email, password):
    email = email.strip().lower()

    conn = get_connection()

    try:
        user = conn.execute(
            "SELECT * FROM users WHERE email=?",
            (email,)
        ).fetchone()

        if not user or not verify_password(
            password,
            user["password_hash"]
        ):
            return {
                "success": False,
                "message": "Invalid email or password."
            }

        token = create_access_token(
            user["id"],
            user["email"]
        )

        return {
            "success": True,
            "message": "Login successful!",
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "username": user["username"],
                "email": user["email"]
            }
        }

    finally:
        conn.close()


# -----------------------------
# Change Password
# -----------------------------

def change_password(user_id, current_password, new_password):

    if len(new_password) < 8:
        return {
            "success": False,
            "message": "New password must contain at least 8 characters."
        }

    if current_password == new_password:
        return {
            "success": False,
            "message": "New password must be different from the current password."
        }

    conn = get_connection()

    try:
        user = conn.execute(
            "SELECT password_hash FROM users WHERE id=?",
            (user_id,)
        ).fetchone()

        if not user:
            return {
                "success": False,
                "message": "User not found."
            }

        if not verify_password(
            current_password,
            user["password_hash"]
        ):
            return {
                "success": False,
                "message": "Current password is incorrect."
            }

        new_hash = hash_password(new_password)

        conn.execute(
            "UPDATE users SET password_hash=? WHERE id=?",
            (new_hash, user_id)
        )

        conn.commit()

        return {
            "success": True,
            "message": "Password changed successfully. Please log in again."
        }

    finally:
        conn.close()

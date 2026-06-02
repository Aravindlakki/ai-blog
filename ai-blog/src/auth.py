import bcrypt
import jwt
from datetime import datetime, timedelta
from typing import Optional, Union
from sqlalchemy.orm import Session
from src.db import User, TeamMember
from src.config import Config, logger

# JWT cryptography utilities
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Generates an encrypted JWT access token with an expiration time."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=Config.JWT_EXPIRY_MINUTES)
    
    to_encode.update({"exp": expire})
    try:
        encoded_jwt = jwt.encode(to_encode, Config.JWT_SECRET, algorithm=Config.JWT_ALGORITHM)
        return encoded_jwt
    except Exception as e:
        logger.error(f"Failed to sign access token: {str(e)}")
        raise e

def decode_access_token(token: str) -> Optional[dict]:
    """Decodes a JWT access token, verifying signature and expiration times.
    
    Returns payload dictionary if valid, or None if expired/corrupted.
    """
    try:
        payload = jwt.decode(token, Config.JWT_SECRET, algorithms=[Config.JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        logger.warning("Token verification failed: Signature has expired.")
        return None
    except jwt.InvalidTokenError as e:
        logger.warning(f"Token verification failed: Invalid structure - {str(e)}")
        return None

# Password cryptography utilities (Bcrypt)
def hash_password(password: str) -> str:
    """Hashes a plain-text password using bcrypt."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    """Verifies a plain-text password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    except Exception as e:
        logger.error(f"Password verification error: {str(e)}")
        return False

# Database user registration
def register_user(db: Session, username: str, email: str, password: str) -> User:
    """Registers a new user in the database.
    
    Raises ValueError if username or email already exists.
    """
    username = username.strip()
    email = email.strip().lower()
    
    if not username or not email or not password:
        raise ValueError("All fields (username, email, password) are required.")
    
    existing_username = db.query(User).filter(User.username == username).first()
    if existing_username:
        logger.warning(f"Registration failed: Username '{username}' already exists.")
        raise ValueError(f"Username '{username}' is already taken.")
        
    existing_email = db.query(User).filter(User.email == email).first()
    if existing_email:
        logger.warning(f"Registration failed: Email '{email}' already exists.")
        raise ValueError("An account with this email address is already registered.")

    hashed_pwd = hash_password(password)
    new_user = User(
        username=username,
        email=email,
        password_hash=hashed_pwd,
        subscription_plan="free",
        credits=5000 # Default free word credits
    )
    
    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        logger.info(f"User registered successfully: {username} (ID: {new_user.id})")
        return new_user
    except Exception as e:
        db.rollback()
        logger.error(f"Database error during user registration: {str(e)}")
        raise ValueError("A database error occurred. Please try again.")

# Database user authentication
def authenticate_user(db: Session, username_or_email: str, password: str) -> Optional[User]:
    """Authenticates a user. Returns User if valid, else None."""
    username_or_email = username_or_email.strip()
    if not username_or_email or not password:
        return None
        
    user = db.query(User).filter(
        (User.username == username_or_email) | (User.email == username_or_email.lower())
    ).first()
    
    if not user:
        return None
        
    if verify_password(password, user.password_hash):
        return user
    return None

# Authorization Helpers: Role-Based Access Control (RBAC)
def check_user_team_permission(db: Session, user_id: int, team_id: int, required_roles: list[str]) -> bool:
    """Verifies if a user belongs to a team and holds one of the required access roles.
    
    Required roles could be: ['admin'], ['admin', 'editor'], etc.
    """
    membership = db.query(TeamMember).filter(
        TeamMember.team_id == team_id,
        TeamMember.user_id == user_id
    ).first()
    
    if not membership:
        return False
        
    return membership.role.lower() in [role.lower() for role in required_roles]

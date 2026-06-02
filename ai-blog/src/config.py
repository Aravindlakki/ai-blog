import os
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Application configuration, cryptographic parameters, and environment validations."""
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "") # Fallback backup model key
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///ai_blog.db")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
    
    # JWT security credentials
    JWT_SECRET = os.getenv("JWT_SECRET", "super-secret-key-change-in-production-123456")
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRY_MINUTES = 30
    
    # API Backend service coordinates
    BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

    @classmethod
    def validate(cls):
        """Validates critical configurations."""
        if not cls.GOOGLE_API_KEY:
            # We don't block start entirely, we will allow dynamic UI API override
            pass

def setup_logging():
    """Sets up standard application-wide logging to console and a file."""
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    level = getattr(logging, Config.LOG_LEVEL, logging.INFO)

    # Configure root logger
    logging.basicConfig(
        level=level,
        format=log_format,
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler("app.log", encoding="utf-8")
        ]
    )
    
    logger = logging.getLogger("AIBlogPlatform")
    logger.info("Logging configured successfully.")
    return logger

# Configure globally
logger = setup_logging()

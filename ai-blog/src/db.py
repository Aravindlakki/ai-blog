import json
from datetime import datetime
from sqlalchemy import (
    create_engine, Column, Integer, String, Text, Float, DateTime, ForeignKey, UniqueConstraint
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from src.config import Config, logger

Base = declarative_base()

class User(Base):
    """User profile, subscription status, and available credit details."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    subscription_plan = Column(String(50), default="free", nullable=False) # free, pro, enterprise
    credits = Column(Integer, default=5000, nullable=False) # Start with 5000 word credits
    created_at = Column(DateTime, default=datetime.now)

    # Relationships
    blogs = relationship("Blog", back_populates="author", cascade="all, delete-orphan")
    team_memberships = relationship("TeamMember", back_populates="user", cascade="all, delete-orphan")
    transactions = relationship("CreditsTransaction", back_populates="user", cascade="all, delete-orphan")
    invoices = relationship("Invoice", back_populates="user", cascade="all, delete-orphan")
    subscriptions = relationship("Subscription", back_populates="user", cascade="all, delete-orphan")

class Team(Base):
    """Business Teams mapping shared workspaces."""
    __tablename__ = "teams"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    # Relationships
    members = relationship("TeamMember", back_populates="team", cascade="all, delete-orphan")
    blogs = relationship("Blog", back_populates="team")

class TeamMember(Base):
    """Associates Users to Teams with Role-Based Access Control permissions (Admin, Editor, Viewer)."""
    __tablename__ = "team_members"

    id = Column(Integer, primary_key=True, autoincrement=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role = Column(String(50), default="viewer", nullable=False) # admin, editor, viewer
    created_at = Column(DateTime, default=datetime.now)

    # Unique constraint
    __table_args__ = (UniqueConstraint('team_id', 'user_id', name='_team_user_uc'),)

    # Relationships
    team = relationship("Team", back_populates="members")
    user = relationship("User", back_populates="team_memberships")

class Blog(Base):
    """Central Content model representing articles and statuses."""
    __tablename__ = "blogs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    slug = Column(String(255), nullable=False)
    content = Column(Text, nullable=False) # Latest markdown revision
    
    # Context options
    topic = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False, index=True)
    tone = Column(String(50), nullable=False)
    keywords = Column(String(255), nullable=True)
    word_count = Column(Integer, nullable=False)
    
    # Ownership
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=True)
    
    # State tracking
    status = Column(String(50), default="draft", nullable=False) # draft, review, published
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    # Relationships
    author = relationship("User", back_populates="blogs")
    team = relationship("Team", back_populates="blogs")
    versions = relationship("BlogVersion", back_populates="blog", cascade="all, delete-orphan")
    metadata_rel = relationship("BlogMetadata", uselist=False, back_populates="blog", cascade="all, delete-orphan")
    schedules = relationship("ScheduledContent", back_populates="blog", cascade="all, delete-orphan")
    analytics = relationship("ContentAnalytics", back_populates="blog", cascade="all, delete-orphan")

class BlogVersion(Base):
    """Stores structural edit histories (revision tracking)."""
    __tablename__ = "blog_versions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    blog_id = Column(Integer, ForeignKey("blogs.id"), nullable=False)
    content = Column(Text, nullable=False)
    version_number = Column(Integer, nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    # Relationships
    blog = relationship("Blog", back_populates="versions")

class BlogMetadata(Base):
    """Stores optimization metrics (SEO suggestions, grammar audit listings, plagiarism checks)."""
    __tablename__ = "blog_metadata"

    id = Column(Integer, primary_key=True, autoincrement=True)
    blog_id = Column(Integer, ForeignKey("blogs.id"), unique=True, nullable=False)
    
    seo_score = Column(Integer, default=0)
    readability_score = Column(Float, default=0.0)
    plagiarism_score = Column(Float, default=0.0)
    
    summary = Column(Text, nullable=True)
    faqs = Column(Text, nullable=True) # JSON array of FAQs
    social_posts = Column(Text, nullable=True) # JSON dict (twitter, linkedin)
    grammar_issues = Column(Text, nullable=True) # JSON list of issues
    seo_suggestions = Column(Text, nullable=True) # JSON list of recommendations

    # Relationships
    blog = relationship("Blog", back_populates="metadata_rel")

class Template(Base):
    """Layout guides for bulk operations."""
    __tablename__ = "templates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    category = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=True)

class Integration(Base):
    """External platform connection details (WordPress, LinkedIn, Medium)."""
    __tablename__ = "integrations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    platform = Column(String(50), nullable=False) # wordpress, linkedin, medium
    api_key = Column(String(255), nullable=True)
    config = Column(Text, nullable=True) # JSON containing endpoints, headers

class ScheduledContent(Base):
    """Queued distributions for scheduled publishing."""
    __tablename__ = "scheduled_content"

    id = Column(Integer, primary_key=True, autoincrement=True)
    blog_id = Column(Integer, ForeignKey("blogs.id"), nullable=False)
    platform = Column(String(50), nullable=False)
    scheduled_time = Column(DateTime, nullable=False)
    status = Column(String(50), default="pending", nullable=False) # pending, published, failed

    # Relationships
    blog = relationship("Blog", back_populates="schedules")

class ContentAnalytics(Base):
    """Publish performance tracker."""
    __tablename__ = "content_analytics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    blog_id = Column(Integer, ForeignKey("blogs.id"), nullable=False)
    views = Column(Integer, default=0)
    clicks = Column(Integer, default=0)
    shares = Column(Integer, default=0)
    engagement_rate = Column(Float, default=0.0)

    # Relationships
    blog = relationship("Blog", back_populates="analytics")

class UserAnalytics(Base):
    """Consolidated generation count metrics for audit lists."""
    __tablename__ = "user_analytics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    words_generated = Column(Integer, default=0)
    blogs_generated = Column(Integer, default=0)

class Subscription(Base):
    """Stripe plans alignment states."""
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    plan = Column(String(50), default="free", nullable=False) # free, pro, enterprise
    status = Column(String(50), default="active", nullable=False) # active, cancelled, expired
    start_date = Column(DateTime, default=datetime.now)
    end_date = Column(DateTime, nullable=True)

    # Relationships
    user = relationship("User", back_populates="subscriptions")

class CreditsTransaction(Base):
    """Tracks updates on available credit limits."""
    __tablename__ = "credits_transactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount = Column(Integer, nullable=False) # Positive (purchase/reward) or negative (usage)
    type = Column(String(50), nullable=False) # purchase, usage, reward, refund
    reason = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.now)

    # Relationships
    user = relationship("User", back_populates="transactions")

class Invoice(Base):
    """Invoice history log."""
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String(50), default="paid", nullable=False) # paid, unpaid, refunded
    created_at = Column(DateTime, default=datetime.now)

    # Relationships
    user = relationship("User", back_populates="invoices")


# ----------------- DB Initialization -----------------
engine = create_engine(
    Config.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in Config.DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Builds all SQLAlchemy structures."""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Enterprise database schema tables created successfully.")
    except Exception as e:
        logger.error(f"Error mapping database tables: {str(e)}")
        raise e

def get_db():
    """Provides transactional session mapping scopes."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

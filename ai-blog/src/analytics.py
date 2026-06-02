import pandas as pd
from sqlalchemy import func
from sqlalchemy.orm import Session
from src.db import Blog
from src.config import logger

def get_user_analytics(db: Session, user_id: int) -> dict:
    """Aggregates blog statistics and metrics for a specific user.
    
    Returns a dictionary of raw aggregates and Pandas DataFrames for charts.
    """
    logger.info(f"Generating analytics dashboard data for user ID: {user_id}")
    
    # 1. Total count calculations
    total_blogs = db.query(Blog).filter(Blog.user_id == user_id).count()
    if total_blogs == 0:
        return {
            "total_blogs": 0,
            "drafts_count": 0,
            "published_count": 0,
            "total_words": 0,
            "avg_word_count": 0,
            "avg_seo_score": 0,
            "category_df": pd.DataFrame(columns=["Category", "Count"]),
            "activity_df": pd.DataFrame(columns=["Date", "Blogs Generated"])
        }
        
    drafts_count = db.query(Blog).filter(Blog.user_id == user_id, Blog.status == "draft").count()
    published_count = db.query(Blog).filter(Blog.user_id == user_id, Blog.status == "published").count()
    
    # 2. Word counts metrics
    word_stats = db.query(
        func.sum(Blog.word_count),
        func.avg(Blog.word_count)
    ).filter(Blog.user_id == user_id).first()
    
    total_words = int(word_stats[0]) if word_stats[0] else 0
    avg_word_count = int(word_stats[1]) if word_stats[1] else 0
    
    # 3. SEO score metrics
    avg_seo = db.query(func.avg(Blog.seo_score)).filter(
        Blog.user_id == user_id, 
        Blog.seo_score.isnot(None)
    ).scalar()
    avg_seo_score = round(float(avg_seo), 1) if avg_seo is not None else 0
    
    # 4. Category breakdown (for pie/bar charts)
    cat_counts = db.query(
        Blog.category,
        func.count(Blog.id)
    ).filter(Blog.user_id == user_id).group_by(Blog.category).all()
    
    category_df = pd.DataFrame(cat_counts, columns=["Category", "Count"])
    
    # 5. User activity over time (for line/area charts)
    # Cast date using SQL function depending on DB engine compatibility (SQLite/PostgreSQL both handle func.date)
    activity = db.query(
        func.date(Blog.created_at).label("date"),
        func.count(Blog.id).label("count")
    ).filter(Blog.user_id == user_id).group_by(func.date(Blog.created_at)).order_by("date").all()
    
    activity_df = pd.DataFrame(activity, columns=["Date", "Blogs Generated"])
    if not activity_df.empty:
        # Convert date to datetime object for clean charting
        activity_df["Date"] = pd.to_datetime(activity_df["Date"])
        
    return {
        "total_blogs": total_blogs,
        "drafts_count": drafts_count,
        "published_count": published_count,
        "total_words": total_words,
        "avg_word_count": avg_word_count,
        "avg_seo_score": avg_seo_score,
        "category_df": category_df,
        "activity_df": activity_df
    }

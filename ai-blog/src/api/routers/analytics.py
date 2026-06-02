from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session
from src.db import get_db, Blog, BlogMetadata, User
from src.api.routers.auth import get_current_user
from src.config import logger

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/dashboard")
def get_dashboard_analytics(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    logger.info(f"Serving REST analytics metrics for user '{user.username}'.")
    
    # Total counts
    total_blogs = db.query(Blog).filter(Blog.author_id == user.id).count()
    if total_blogs == 0:
        return {
            "total_blogs": 0,
            "total_words": 0,
            "avg_seo_score": 0.0,
            "published_count": 0,
            "drafts_count": 0,
            "category_breakdown": [],
            "activity_timeline": [],
            "recent_operations": []
        }

    drafts = db.query(Blog).filter(Blog.author_id == user.id, Blog.status == "draft").count()
    published = db.query(Blog).filter(Blog.author_id == user.id, Blog.status == "published").count()
    
    # Word count metrics
    total_words = db.query(func.sum(Blog.word_count)).filter(Blog.author_id == user.id).scalar() or 0
    
    # SEO Score metrics
    avg_seo = db.query(func.avg(BlogMetadata.seo_score)).join(Blog).filter(Blog.author_id == user.id).scalar() or 0.0
    avg_seo_score = round(float(avg_seo), 1)

    # Categories breakdown
    cat_counts = db.query(
        Blog.category,
        func.count(Blog.id)
    ).filter(Blog.author_id == user.id).group_by(Blog.category).all()
    
    category_breakdown = [{"category": row[0], "count": row[1]} for row in cat_counts]

    # Activity over time (daily generation counts)
    activity = db.query(
        func.date(Blog.created_at).label("date"),
        func.count(Blog.id).label("count")
    ).filter(Blog.author_id == user.id).group_by(func.date(Blog.created_at)).order_by("date").all()
    
    activity_timeline = [{"date": str(row[0]), "count": row[1]} for row in activity]

    # Recent articles listing (last 3 entries)
    recent = db.query(Blog).filter(Blog.author_id == user.id).order_by(Blog.created_at.desc()).limit(3).all()
    recent_operations = [
        {
            "id": r.id,
            "title": r.title,
            "category": r.category,
            "status": r.status,
            "seo_score": r.metadata_rel.seo_score if r.metadata_rel else 0,
            "summary": r.metadata_rel.summary if r.metadata_rel else ""
        } for r in recent
    ]

    return {
        "total_blogs": total_blogs,
        "total_words": int(total_words),
        "avg_seo_score": avg_seo_score,
        "published_count": published,
        "drafts_count": drafts,
        "category_breakdown": category_breakdown,
        "activity_timeline": activity_timeline,
        "recent_operations": recent_operations
    }

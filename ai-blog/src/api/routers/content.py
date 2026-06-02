import json
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from src.db import get_db, Blog, BlogVersion, BlogMetadata, User, CreditsTransaction, ScheduledContent
from src.auth import check_user_team_permission
from src.api.routers.auth import get_current_user
from src.ai import BlogGenerator
from src.utils import calculate_readability, ContentQualityAuditor
from src.config import logger

router = APIRouter(prefix="/content", tags=["Content Management"])

# Pydantic Schemas
class GenerateRequest(BaseModel):
    topic: str
    category: str
    tone: str
    word_count: int
    keywords: Optional[str] = None
    team_id: Optional[int] = None

class EditRequest(BaseModel):
    title: str
    content: str
    status: str # draft, review, published

class ScheduleRequest(BaseModel):
    platform: str
    scheduled_time: str # ISO string

# Endpoints
@router.post("/generate")
def generate_content(
    payload: GenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 1. Validation checks
    if user.subscription_plan == "free" and payload.word_count > 1000:
        raise HTTPException(
            status_code=400,
            detail="Free Tier limits generation to 1000 words maximum. Upgrade to Pro/Enterprise for higher limits."
        )
        
    # Check credit balance
    if user.credits < payload.word_count:
        raise HTTPException(
            status_code=402,
            detail=f"Insufficient word credits. Required: {payload.word_count}, Available: {user.credits}. Purchase more credits or upgrade plan."
        )

    try:
        # 2. Invoke generator (Google Gemini with OpenAI fallback)
        generator = BlogGenerator()
        ai_result = generator.generate_blog(
            topic=payload.topic,
            category=payload.category,
            tone=payload.tone,
            word_count=payload.word_count,
            keywords=payload.keywords
        )
        
        # 3. Quality scoring
        readability_val = calculate_readability(ai_result.content)
        grammar_issues = ContentQualityAuditor.audit_grammar_basic(ai_result.content)
        plag_data = ContentQualityAuditor.check_plagiarism_placeholder(ai_result.content)

        # 4. Save Blog entry
        slug = payload.topic.lower().replace(" ", "-").replace("/", "-")
        new_blog = Blog(
            title=ai_result.title,
            slug=slug,
            content=ai_result.content,
            topic=payload.topic,
            category=payload.category,
            tone=payload.tone,
            keywords=payload.keywords,
            word_count=payload.word_count,
            author_id=user.id,
            team_id=payload.team_id,
            status="draft"
        )
        db.add(new_blog)
        db.commit()
        db.refresh(new_blog)

        # 5. Save version 1
        v1 = BlogVersion(
            blog_id=new_blog.id,
            content=ai_result.content,
            version_number=1,
            created_by=user.id
        )
        db.add(v1)

        # 6. Save optimization metadata
        meta = BlogMetadata(
            blog_id=new_blog.id,
            seo_score=ai_result.seo_score,
            readability_score=readability_val,
            plagiarism_score=plag_data["similarity_score"],
            summary=ai_result.summary,
            faqs=json.dumps([f.model_dump() for f in ai_result.faqs]),
            social_posts=json.dumps(ai_result.social_posts.model_dump()),
            grammar_issues=json.dumps(grammar_issues),
            seo_suggestions=json.dumps(ai_result.seo_suggestions)
        )
        db.add(meta)

        # 7. Deduct word credits
        user.credits -= payload.word_count
        credit_log = CreditsTransaction(
            user_id=user.id,
            amount=-payload.word_count,
            type="usage",
            reason=f"Generated blog topic: '{payload.topic}'"
        )
        db.add(credit_log)

        db.commit()
        logger.info(f"User {user.username} successfully generated article ID {new_blog.id}. Credits charged: {payload.word_count}")

        return {
            "blog_id": new_blog.id,
            "title": new_blog.title,
            "content": new_blog.content,
            "metadata": {
                "seo_score": meta.seo_score,
                "readability_score": meta.readability_score,
                "summary": meta.summary,
                "faqs": ai_result.faqs,
                "social_posts": ai_result.social_posts,
                "grammar_issues": grammar_issues,
                "plagiarism_score": meta.plagiarism_score,
                "seo_suggestions": ai_result.seo_suggestions
            }
        }

    except Exception as e:
        db.rollback()
        logger.error(f"Failed generation controller: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Generation failed: {str(e)}")

@router.get("/list")
def list_blogs(
    category: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    team_id: Optional[int] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(Blog)
    
    # Filter by user ownership OR team member access
    if team_id:
        query = query.filter(Blog.team_id == team_id)
    else:
        query = query.filter((Blog.author_id == user.id) | (Blog.team_id.is_(None)))

    if category:
        query = query.filter(Blog.category == category)
    if status:
        query = query.filter(Blog.status == status)
    if search:
        query = query.filter(
            (Blog.title.like(f"%{search}%")) | (Blog.content.like(f"%{search}%"))
        )

    blogs = query.order_by(Blog.created_at.desc()).all()
    
    results = []
    for b in blogs:
        results.append({
            "id": b.id,
            "title": b.title,
            "topic": b.topic,
            "category": b.category,
            "tone": b.tone,
            "word_count": b.word_count,
            "status": b.status,
            "created_at": b.created_at,
            "seo_score": b.metadata_rel.seo_score if b.metadata_rel else None,
            "summary": b.metadata_rel.summary if b.metadata_rel else None
        })
    return results

@router.get("/{blog_id}")
def get_blog(
    blog_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    blog = db.query(Blog).filter(Blog.id == blog_id).first()
    if not blog:
        raise HTTPException(status_code=404, detail="Blog entry not found.")
        
    # Check auth mapping
    if blog.author_id != user.id and blog.team_id is None:
        raise HTTPException(status_code=403, detail="Access denied to private content.")
        
    meta = blog.metadata_rel
    
    return {
        "id": blog.id,
        "title": blog.title,
        "content": blog.content,
        "topic": blog.topic,
        "category": blog.category,
        "tone": blog.tone,
        "keywords": blog.keywords,
        "status": blog.status,
        "team_id": blog.team_id,
        "seo_score": meta.seo_score if meta else 0,
        "readability_score": meta.readability_score if meta else 0.0,
        "plagiarism_score": meta.plagiarism_score if meta else 0.0,
        "summary": meta.summary if meta else "",
        "faqs": json.loads(meta.faqs) if meta and meta.faqs else [],
        "social_posts": json.loads(meta.social_posts) if meta and meta.social_posts else {},
        "grammar_issues": json.loads(meta.grammar_issues) if meta and meta.grammar_issues else [],
        "seo_suggestions": json.loads(meta.seo_suggestions) if meta and meta.seo_suggestions else []
    }

@router.put("/{blog_id}")
def edit_blog(
    blog_id: int,
    payload: EditRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    blog = db.query(Blog).filter(Blog.id == blog_id).first()
    if not blog:
        raise HTTPException(status_code=404, detail="Blog entry not found.")
        
    # Check permissions (Team Check or Author Check)
    if blog.team_id:
        # Check if user has edit rights in team (Admin or Editor)
        if not check_user_team_permission(db, user.id, blog.team_id, ["admin", "editor"]):
            raise HTTPException(status_code=403, detail="Write permissions denied for this team workspace.")
    elif blog.author_id != user.id:
        raise HTTPException(status_code=403, detail="Permission denied to edit this article.")

    # Get latest version number
    latest_version = db.query(BlogVersion).filter(BlogVersion.blog_id == blog.id).order_by(BlogVersion.version_number.desc()).first()
    next_ver = (latest_version.version_number + 1) if latest_version else 1

    # Edit fields
    blog.title = payload.title
    blog.content = payload.content
    blog.status = payload.status
    
    # Save a revision version
    revision = BlogVersion(
        blog_id=blog.id,
        content=payload.content,
        version_number=next_ver,
        created_by=user.id
    )
    db.add(revision)

    # Recalculate audit statistics
    meta = blog.metadata_rel
    if meta:
        meta.readability_score = calculate_readability(payload.content)
        meta.grammar_issues = json.dumps(ContentQualityAuditor.audit_grammar_basic(payload.content))
        
    db.commit()
    logger.info(f"Article ID {blog.id} updated to version {next_ver} by user {user.username}.")
    
    return {"message": "Blog updated successfully.", "version": next_ver}

@router.delete("/{blog_id}")
def delete_blog(
    blog_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    blog = db.query(Blog).filter(Blog.id == blog_id).first()
    if not blog:
        raise HTTPException(status_code=404, detail="Blog entry not found.")
        
    if blog.author_id != user.id:
        raise HTTPException(status_code=403, detail="Permission denied to delete this article.")
        
    db.delete(blog)
    db.commit()
    logger.info(f"Article ID {blog_id} deleted successfully.")
    return {"message": "Article deleted successfully."}

@router.get("/{blog_id}/versions")
def list_versions(
    blog_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    blog = db.query(Blog).filter(Blog.id == blog_id).first()
    if not blog:
        raise HTTPException(status_code=404, detail="Blog entry not found.")
        
    if blog.author_id != user.id and blog.team_id is None:
        raise HTTPException(status_code=403, detail="Access denied to revision log.")
        
    versions = db.query(BlogVersion).filter(BlogVersion.blog_id == blog_id).order_by(BlogVersion.version_number.desc()).all()
    
    return [
        {
            "id": v.id,
            "version_number": v.version_number,
            "created_at": v.created_at,
            "content_preview": v.content[:150] + "..." if len(v.content) > 150 else v.content
        } for v in versions
    ]

@router.post("/{blog_id}/revert/{version_number}")
def revert_version(
    blog_id: int,
    version_number: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    blog = db.query(Blog).filter(Blog.id == blog_id).first()
    if not blog:
        raise HTTPException(status_code=404, detail="Blog entry not found.")
        
    if blog.author_id != user.id:
        raise HTTPException(status_code=403, detail="Permission denied to revert revision.")

    target_revision = db.query(BlogVersion).filter(
        BlogVersion.blog_id == blog_id,
        BlogVersion.version_number == version_number
    ).first()
    
    if not target_revision:
        raise HTTPException(status_code=404, detail="Selected revision not found.")

    # Edit latest content
    blog.content = target_revision.content
    
    # Save a new version tracking this revert
    latest_version = db.query(BlogVersion).filter(BlogVersion.blog_id == blog.id).order_by(BlogVersion.version_number.desc()).first()
    next_ver = latest_version.version_number + 1
    
    revert_log = BlogVersion(
        blog_id=blog.id,
        content=target_revision.content,
        version_number=next_ver,
        created_by=user.id
    )
    db.add(revert_log)
    
    db.commit()
    logger.info(f"Article ID {blog.id} reverted to content of version {version_number}. Recorded as version {next_ver}.")
    return {"message": "Content reverted successfully.", "version": next_ver}

@router.post("/{blog_id}/schedule")
def schedule_blog(
    blog_id: int,
    payload: ScheduleRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    blog = db.query(Blog).filter(Blog.id == blog_id).first()
    if not blog:
        raise HTTPException(status_code=404, detail="Blog entry not found.")
        
    if blog.author_id != user.id:
        raise HTTPException(status_code=403, detail="Permission denied.")

    try:
        parsed_time = datetime.fromisoformat(payload.scheduled_time.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid ISO date format.")

    sched = ScheduledContent(
        blog_id=blog.id,
        platform=payload.platform,
        scheduled_time=parsed_time,
        status="pending"
    )
    db.add(sched)
    db.commit()
    
    logger.info(f"Article ID {blog_id} queued for distribution to {payload.platform} at {parsed_time}.")
    return {"message": f"Successfully scheduled for publication on {payload.platform}."}

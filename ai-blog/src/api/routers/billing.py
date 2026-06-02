from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from src.db import get_db, User, Subscription, CreditsTransaction, Invoice
from src.api.routers.auth import get_current_user
from src.config import logger

router = APIRouter(prefix="/billing", tags=["Billing & Subscription Management"])

# Pydantic Schemas
class UpgradeRequest(BaseModel):
    plan: str # pro, enterprise

class CreditPurchaseRequest(BaseModel):
    credit_amount: int # e.g. 50000 words

# Endpoints
@router.get("/subscription")
def get_subscription_details(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Get active subscription details
    sub = db.query(Subscription).filter(
        Subscription.user_id == user.id,
        Subscription.status == "active"
    ).order_by(Subscription.start_date.desc()).first()
    
    plan_limits = {
        "free": {"posts_month": 5, "words_month": 5000, "team_members": 1},
        "pro": {"posts_month": "Unlimited", "words_month": 100000, "team_members": 5},
        "enterprise": {"posts_month": "Unlimited", "words_month": "Unlimited", "team_members": "Unlimited"}
    }
    
    return {
        "plan": user.subscription_plan,
        "credits_remaining": user.credits,
        "limits": plan_limits.get(user.subscription_plan, plan_limits["free"]),
        "subscription_active": sub is not None,
        "start_date": sub.start_date if sub else None,
        "end_date": sub.end_date if sub else None
    }

@router.post("/upgrade")
def upgrade_subscription(
    payload: UpgradeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    plan = payload.plan.lower()
    if plan not in ["pro", "enterprise"]:
        raise HTTPException(status_code=400, detail="Invalid plan selected. Choose 'pro' or 'enterprise'.")
        
    prices = {"pro": 29.00, "enterprise": 99.00}
    credit_rewards = {"pro": 100000, "enterprise": 1000000}
    
    cost = prices[plan]
    reward = credit_rewards[plan]

    try:
        # 1. Update user profile plan
        user.subscription_plan = plan
        user.credits += reward
        
        # 2. Record billing invoice
        invoice = Invoice(
            user_id=user.id,
            amount=cost,
            status="paid"
        )
        db.add(invoice)
        
        # 3. Create credit allocation transaction
        tx = CreditsTransaction(
            user_id=user.id,
            amount=reward,
            type="purchase",
            reason=f"Subscription upgrade to {plan.upper()} tier"
        )
        db.add(tx)
        
        # 4. Update subscription log
        sub = Subscription(
            user_id=user.id,
            plan=plan,
            status="active"
        )
        db.add(sub)
        
        db.commit()
        logger.info(f"User {user.username} successfully upgraded subscription to {plan.upper()}. Charged: ${cost}, Rewarded: {reward} credits.")
        
        return {
            "message": f"Successfully upgraded to {plan.upper()} plan!",
            "plan": plan,
            "credits_credited": reward,
            "new_balance": user.credits
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Billing upgrade error: {str(e)}")
        raise HTTPException(status_code=500, detail="Transaction payment failed.")

@router.post("/credits/purchase")
def purchase_credits(
    payload: CreditPurchaseRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if payload.credit_amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive.")
        
    # Rate: $0.20 per 1,000 words
    cost = round((payload.credit_amount / 1000) * 0.20, 2)
    
    try:
        user.credits += payload.credit_amount
        
        # Invoice
        invoice = Invoice(
            user_id=user.id,
            amount=cost,
            status="paid"
        )
        db.add(invoice)
        
        # Transaction
        tx = CreditsTransaction(
            user_id=user.id,
            amount=payload.credit_amount,
            type="purchase",
            reason=f"Ad-hoc purchase of {payload.credit_amount} word credits"
        )
        db.add(tx)
        
        db.commit()
        logger.info(f"User {user.username} purchased {payload.credit_amount} credits for ${cost}.")
        
        return {
            "message": "Credits purchased successfully.",
            "purchased": payload.credit_amount,
            "cost": cost,
            "new_balance": user.credits
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Credit purchase transaction failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Payment processing failed.")

@router.get("/invoices")
def get_invoices(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    invoices = db.query(Invoice).filter(Invoice.user_id == user.id).order_by(Invoice.created_at.desc()).all()
    return [
        {
            "id": inv.id,
            "amount": inv.amount,
            "status": inv.status,
            "created_at": inv.created_at
        } for inv in invoices
    ]

@router.get("/transactions")
def get_transactions(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    txs = db.query(CreditsTransaction).filter(CreditsTransaction.user_id == user.id).order_by(CreditsTransaction.created_at.desc()).all()
    return [
        {
            "id": t.id,
            "amount": t.amount,
            "type": t.type,
            "reason": t.reason,
            "created_at": t.created_at
        } for t in txs
    ]

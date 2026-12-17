from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Listing, Report, User
from ..auth import require_admin
from .listings import serialize

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/pending")
def pending(db: Session = Depends(get_db)):
    rows = db.query(Listing).filter(Listing.status == "pending").order_by(Listing.created_at)
    return [serialize(l) for l in rows]


@router.post("/listings/{listing_id}/{action}")
def moderate(listing_id: int, action: str, db: Session = Depends(get_db)):
    if action not in ("approve", "reject"):
        raise HTTPException(400, "Action invalide")
    l = db.get(Listing, listing_id)
    if not l:
        raise HTTPException(404, "Annonce introuvable")
    l.status = "approved" if action == "approve" else "rejected"
    db.commit()
    return serialize(l)


@router.get("/reports")
def reports(db: Session = Depends(get_db)):
    rows = db.query(Report).order_by(Report.created_at.desc()).all()
    return [{"id": r.id, "reason": r.reason, "created_at": r.created_at.isoformat(),
             "listing": {"id": r.listing.id, "title": r.listing.title, "status": r.listing.status}}
            for r in rows]


@router.post("/users/{user_id}/verify")
def verify_user(user_id: int, db: Session = Depends(get_db)):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(404, "Utilisateur introuvable")
    u.verified = True
    db.commit()
    return {"id": u.id, "verified": True}

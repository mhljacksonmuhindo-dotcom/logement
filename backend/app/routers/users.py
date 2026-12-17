from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User
from ..schemas import RegisterIn, LoginIn
from ..auth import hash_password, verify_password, create_token, get_current_user
from ..utils import normalize_phone, is_valid_phone

router = APIRouter(prefix="/auth", tags=["auth"])


def user_out(u: User):
    return {"id": u.id, "name": u.name, "phone": u.phone, "role": u.role, "verified": u.verified}


@router.post("/register")
def register(data: RegisterIn, db: Session = Depends(get_db)):
    if data.role not in ("student", "landlord"):
        raise HTTPException(400, "Rôle invalide")
    phone = normalize_phone(data.phone)
    if not is_valid_phone(phone):
        raise HTTPException(400, "Numéro de téléphone invalide")
    if db.query(User).filter(User.phone == phone).first():
        raise HTTPException(409, "Ce numéro est déjà inscrit")
    user = User(name=data.name.strip(), phone=phone,
                password_hash=hash_password(data.password), role=data.role)
    db.add(user)
    db.commit()
    return {"token": create_token(user.id), "user": user_out(user)}


@router.post("/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.phone == normalize_phone(data.phone)).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Numéro ou mot de passe incorrect")
    return {"token": create_token(user.id), "user": user_out(user)}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return user_out(user)

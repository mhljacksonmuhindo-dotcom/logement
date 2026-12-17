import os
from datetime import datetime, timedelta
import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from .database import get_db
from .models import User

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    # Pas de valeur par défaut : une clé connue (visible sur GitHub) permettrait
    # de fabriquer un token admin. Génère-en une :
    #   python -c "import secrets; print(secrets.token_hex(32))"
    raise RuntimeError("La variable d'environnement SECRET_KEY est obligatoire (voir .env.example).")
ALGORITHM = "HS256"
TOKEN_HOURS = 24 * 7

oauth2 = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def create_token(user_id: int) -> str:
    exp = datetime.utcnow() + timedelta(hours=TOKEN_HOURS)
    return jwt.encode({"sub": str(user_id), "exp": exp}, SECRET_KEY, algorithm=ALGORITHM)


def get_optional_user(token: str | None = Depends(oauth2), db: Session = Depends(get_db)):
    if not token:
        return None
    try:
        user_id = int(jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])["sub"])
    except (JWTError, KeyError, ValueError):
        return None
    return db.get(User, user_id)


def get_current_user(user: User | None = Depends(get_optional_user)):
    if not user:
        raise HTTPException(401, "Connecte-toi pour continuer")
    return user


def require_landlord(user: User = Depends(get_current_user)):
    if user.role not in ("landlord", "admin"):
        raise HTTPException(403, "Réservé aux bailleurs")
    return user


def require_admin(user: User = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(403, "Réservé aux administrateurs")
    return user

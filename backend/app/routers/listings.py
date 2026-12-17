import io
import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from PIL import Image
from sqlalchemy import or_, and_, func
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Listing, Photo, Favorite, Report, University, User
from ..schemas import ReportIn, StatusIn
from ..auth import get_optional_user, get_current_user, require_landlord
from ..utils import haversine_km, price_usd, FX_RATE

router = APIRouter(tags=["listings"])
UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)
MAX_PHOTOS = 6
MAX_PHOTO_BYTES = 8 * 1024 * 1024   # 8 Mo par photo, avant compression
KINDS = ("chambre", "studio", "appartement")
VISIBLE = ("approved", "rented")    # statuts visibles publiquement

# Refuse les images aux dimensions absurdes (protection contre les "decompression bombs")
Image.MAX_IMAGE_PIXELS = 40_000_000


def serialize(l: Listing, uni: University | None = None, fav_ids: set | None = None):
    out = {
        "id": l.id, "title": l.title, "description": l.description,
        "price": l.price, "currency": l.currency,
        "price_usd": round(price_usd(l.price, l.currency), 2),
        "price_cdf": round(l.price * FX_RATE if l.currency == "USD" else l.price),
        "kind": l.kind, "commune": l.commune, "landmark": l.landmark,
        "latitude": l.latitude, "longitude": l.longitude,
        "has_water": l.has_water, "has_electricity": l.has_electricity,
        "status": l.status, "created_at": l.created_at.isoformat(),
        "photos": [f"/uploads/{p.path}" for p in l.photos],
        "landlord": {"id": l.landlord.id, "name": l.landlord.name,
                     "phone": l.landlord.phone, "verified": l.landlord.verified},
        "distance_km": None,
        "is_favorite": bool(fav_ids and l.id in fav_ids),
    }
    if uni and l.latitude is not None and l.longitude is not None:
        out["distance_km"] = round(haversine_km(l.latitude, l.longitude, uni.latitude, uni.longitude), 2)
    return out


def delete_photo_files(names):
    for name in names:
        (UPLOAD_DIR / name).unlink(missing_ok=True)


def fav_ids_of(db: Session, user: User | None) -> set:
    if not user:
        return set()
    return {f.listing_id for f in db.query(Favorite).filter(Favorite.user_id == user.id)}


def save_photo(upload: UploadFile) -> str:
    """Redimensionne et compresse la photo (connexion lente et chère)."""
    data = upload.file.read(MAX_PHOTO_BYTES + 1)   # ne lit jamais plus que la limite
    if len(data) > MAX_PHOTO_BYTES:
        raise HTTPException(413, "Photo trop lourde (8 Mo maximum)")
    try:
        img = Image.open(io.BytesIO(data))
        img = img.convert("RGB")
    except Exception:
        raise HTTPException(400, "Image invalide")
    img.thumbnail((1280, 1280))
    name = f"{uuid.uuid4().hex}.jpg"
    img.save(UPLOAD_DIR / name, "JPEG", quality=75, optimize=True)
    return name


@router.get("/universities")
def universities(db: Session = Depends(get_db)):
    return [{"id": u.id, "name": u.name, "latitude": u.latitude, "longitude": u.longitude}
            for u in db.query(University).all()]


@router.get("/communes")
def communes(db: Session = Depends(get_db)):
    rows = db.query(Listing.commune).filter(Listing.status == "approved").distinct().all()
    unique = {}
    for (name,) in rows:
        if name:
            unique.setdefault(name.strip().lower(), name.strip())
    return sorted(unique.values())


@router.get("/listings")
def search(
    commune: str | None = None,
    kind: str | None = None,
    max_price_usd: float | None = None,
    water: bool | None = None,
    electricity: bool | None = None,
    university_id: int | None = None,
    max_distance_km: float | None = None,
    sort: str = "recent",  # recent / price / distance
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    q = db.query(Listing).filter(Listing.status == "approved")
    if commune:
        q = q.filter(func.lower(Listing.commune) == commune.strip().lower())
    if kind:
        q = q.filter(Listing.kind == kind)
    if water:
        q = q.filter(Listing.has_water.is_(True))
    if electricity:
        q = q.filter(Listing.has_electricity.is_(True))
    if max_price_usd is not None:
        q = q.filter(or_(
            and_(Listing.currency == "USD", Listing.price <= max_price_usd),
            and_(Listing.currency == "CDF", Listing.price <= max_price_usd * FX_RATE),
        ))
    uni = db.get(University, university_id) if university_id else None
    favs = fav_ids_of(db, user)
    items = [serialize(l, uni, favs) for l in q.all()]
    if uni and max_distance_km is not None:
        items = [i for i in items if i["distance_km"] is not None and i["distance_km"] <= max_distance_km]
    if sort == "price":
        items.sort(key=lambda i: i["price_usd"])
    elif sort == "distance" and uni:
        items.sort(key=lambda i: (i["distance_km"] is None, i["distance_km"]))
    else:
        items.sort(key=lambda i: i["created_at"], reverse=True)
    return items


@router.get("/listings/mine")
def my_listings(user: User = Depends(require_landlord), db: Session = Depends(get_db)):
    rows = db.query(Listing).filter(Listing.landlord_id == user.id).order_by(Listing.created_at.desc())
    return [serialize(l) for l in rows]


@router.get("/listings/favorites")
def my_favorites(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    favs = fav_ids_of(db, user)
    rows = db.query(Listing).filter(Listing.id.in_(favs), Listing.status.in_(VISIBLE)).all() if favs else []
    return [serialize(l, None, favs) for l in rows]


@router.get("/listings/{listing_id}")
def detail(listing_id: int, university_id: int | None = None,
           user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    l = db.get(Listing, listing_id)
    visible = l and (l.status in ("approved", "rented") or
                     (user and (user.role == "admin" or user.id == l.landlord_id)))
    if not visible:
        raise HTTPException(404, "Annonce introuvable")
    uni = db.get(University, university_id) if university_id else None
    return serialize(l, uni, fav_ids_of(db, user))


@router.post("/listings", status_code=201)
def create(
    title: str = Form(...),
    price: float = Form(...),
    currency: str = Form("USD"),
    kind: str = Form("chambre"),
    commune: str = Form(...),
    landmark: str = Form(""),
    description: str = Form(""),
    latitude: float | None = Form(None),
    longitude: float | None = Form(None),
    has_water: bool = Form(False),
    has_electricity: bool = Form(False),
    photos: list[UploadFile] = File(default=[]),
    user: User = Depends(require_landlord),
    db: Session = Depends(get_db),
):
    if currency not in ("USD", "CDF"):
        raise HTTPException(400, "Devise invalide")
    if kind not in KINDS:
        raise HTTPException(400, "Type invalide (chambre, studio ou appartement)")
    if price <= 0:
        raise HTTPException(400, "Le prix doit être positif")
    if not commune.strip():
        raise HTTPException(400, "La commune est obligatoire")
    if (latitude is None) != (longitude is None):
        raise HTTPException(400, "Latitude et longitude vont ensemble")
    if latitude is not None and not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise HTTPException(400, "Coordonnées GPS invalides")
    photos = [p for p in photos if p.filename]
    if len(photos) > MAX_PHOTOS:
        raise HTTPException(400, f"Maximum {MAX_PHOTOS} photos")
    listing = Listing(
        landlord_id=user.id, title=title.strip(), price=price, currency=currency,
        kind=kind, commune=commune.strip(), landmark=landmark.strip(),
        description=description.strip(), latitude=latitude, longitude=longitude,
        has_water=has_water, has_electricity=has_electricity,
        # un bailleur vérifié ou un admin est publié directement
        status="approved" if (user.role == "admin" or user.verified) else "pending",
    )
    saved = []
    try:
        for p in photos:
            name = save_photo(p)
            saved.append(name)
            listing.photos.append(Photo(path=name))
        db.add(listing)
        db.commit()
    except Exception:
        # une photo invalide ne doit pas laisser des fichiers orphelins sur le disque
        db.rollback()
        delete_photo_files(saved)
        raise
    return serialize(listing)


@router.patch("/listings/{listing_id}/status")
def set_status(listing_id: int, data: StatusIn, user: User = Depends(require_landlord),
               db: Session = Depends(get_db)):
    l = db.get(Listing, listing_id)
    if not l or (l.landlord_id != user.id and user.role != "admin"):
        raise HTTPException(404, "Annonce introuvable")
    if data.status not in ("approved", "rented"):
        raise HTTPException(400, "Statut invalide")
    if l.status in ("pending", "rejected") and user.role != "admin":
        raise HTTPException(400, "Annonce pas encore validée")
    l.status = data.status
    db.commit()
    return serialize(l)


@router.delete("/listings/{listing_id}", status_code=204)
def delete(listing_id: int, user: User = Depends(require_landlord), db: Session = Depends(get_db)):
    l = db.get(Listing, listing_id)
    if not l or (l.landlord_id != user.id and user.role != "admin"):
        raise HTTPException(404, "Annonce introuvable")
    db.query(Favorite).filter(Favorite.listing_id == l.id).delete()
    db.query(Report).filter(Report.listing_id == l.id).delete()
    photo_files = [p.path for p in l.photos]
    db.delete(l)
    db.commit()
    delete_photo_files(photo_files)


@router.post("/listings/{listing_id}/favorite")
def toggle_favorite(listing_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    l = db.get(Listing, listing_id)
    if not l or l.status not in VISIBLE:
        raise HTTPException(404, "Annonce introuvable")
    fav = db.query(Favorite).filter_by(user_id=user.id, listing_id=listing_id).first()
    if fav:
        db.delete(fav)
        db.commit()
        return {"is_favorite": False}
    db.add(Favorite(user_id=user.id, listing_id=listing_id))
    db.commit()
    return {"is_favorite": True}


@router.post("/listings/{listing_id}/report", status_code=201)
def report(listing_id: int, data: ReportIn, user: User = Depends(get_current_user),
           db: Session = Depends(get_db)):
    if not db.get(Listing, listing_id):
        raise HTTPException(404, "Annonce introuvable")
    db.add(Report(listing_id=listing_id, user_id=user.id, reason=data.reason.strip()))
    db.commit()
    return {"ok": True}

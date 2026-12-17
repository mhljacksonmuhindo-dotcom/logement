import os
import sys

from app.database import Base, engine, SessionLocal, DATABASE_URL
from app.models import User, University, Listing
from app.auth import hash_password
from app.utils import normalize_phone

IS_LOCAL = DATABASE_URL.startswith("sqlite")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")
ADMIN_PHONE = normalize_phone(os.getenv("ADMIN_PHONE", "0990000000"))

if not IS_LOCAL and not ADMIN_PASSWORD:
    sys.exit("Base distante détectée : définis ADMIN_PASSWORD (et ADMIN_PHONE) avant de lancer le seed.")
if ADMIN_PASSWORD is None:
    ADMIN_PASSWORD = "admin1234"

Base.metadata.create_all(bind=engine)
db = SessionLocal()

if db.query(User).count():
    print("Base déjà remplie.")
    raise SystemExit

db.add_all([
    University(name="UNILUK (Lukanga)", latitude=-0.0603, longitude=29.3009),
    University(name="UCG (Butembo)", latitude=0.1420, longitude=29.2800),
    University(name="UAC (Butembo)", latitude=0.1350, longitude=29.2950),
])
admin = User(name="Admin", phone=ADMIN_PHONE, password_hash=hash_password(ADMIN_PASSWORD),
             role="admin", verified=True)
db.add(admin)

if not IS_LOCAL:
    db.commit()
    print(f"OK — universités et admin ({ADMIN_PHONE}) créés. Aucune donnée de démo en production.")
    raise SystemExit

landlord = User(name="Papa Mukendi", phone=normalize_phone("0810000000"),
                password_hash=hash_password("bailleur123"), role="landlord", verified=True)
student = User(name="Étudiant Démo", phone=normalize_phone("0820000000"),
               password_hash=hash_password("etudiant123"))
db.add_all([landlord, student])
db.flush()

demo = [
    ("Chambre simple près de l'UNILUK", 60, "USD", "chambre", "Lukanga", "Derrière le campus UNILUK", -0.0603, 29.3009, True, True),
    ("Studio meublé à Lukanga", 150, "USD", "studio", "Lukanga", "En face de l'église adventiste", -0.0580, 29.3020, True, True),
    ("Chambre économique Lukanga", 250000, "CDF", "chambre", "Lukanga", "Près du marché de Lukanga", -0.0620, 29.2990, False, True),
    ("Appartement 2 chambres Lukanga", 300, "USD", "appartement", "Lukanga", "Avenue principale du campus", -0.0590, 29.3030, True, True),
    ("Chambre à partager à Lukanga", 40, "USD", "chambre", "Lukanga", "Quartier résidentiel", -0.0610, 29.2980, False, False),
]
for t, p, c, k, com, lm, lat, lon, w, e in demo:
    db.add(Listing(landlord_id=landlord.id, title=t, price=p, currency=c, kind=k, commune=com,
                   landmark=lm, latitude=lat, longitude=lon, has_water=w, has_electricity=e,
                   description="Annonce de démonstration.", status="approved"))
db.commit()
print(f"OK (local) — admin: {ADMIN_PHONE} / {ADMIN_PASSWORD} | bailleur: 0810000000 / bailleur123 | étudiant: 0820000000 / etudiant123")
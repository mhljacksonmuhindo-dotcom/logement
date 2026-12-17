"""Remplit la base : python seed.py

- En local (SQLite) : crée les universités, 3 comptes de démo et 5 annonces.
- Sur une base distante (PostgreSQL, production) : crée UNIQUEMENT les universités
  et un compte admin, et exige ADMIN_PASSWORD. Aucun compte de démo avec un mot
  de passe public n'est jamais créé en production.

Les coordonnées GPS sont approximatives (démo).
"""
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
    ADMIN_PASSWORD = "admin1234"  # démo locale uniquement

Base.metadata.create_all(bind=engine)
db = SessionLocal()

if db.query(User).count():
    print("Base déjà remplie.")
    raise SystemExit

db.add_all([
    University(name="UNIKIN (Mont-Amba)", latitude=-4.4286, longitude=15.3103),
    University(name="UPN (Ngaliema)", latitude=-4.3590, longitude=15.2540),
    University(name="UCC (Limete)", latitude=-4.3880, longitude=15.3330),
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
    ("Chambre simple près de l'UNIKIN", 60, "USD", "chambre", "Lemba", "Derrière l'arrêt Pompage", -4.4210, 15.3120, True, True),
    ("Studio meublé à Limete", 150, "USD", "studio", "Limete", "En face de l'église Saint-Paul", -4.3860, 15.3300, True, True),
    ("Chambre économique Kasa-Vubu", 250000, "CDF", "chambre", "Kasa-Vubu", "Près du marché", -4.3400, 15.3000, False, True),
    ("Appartement 2 chambres Ngaliema", 300, "USD", "appartement", "Ngaliema", "Avenue de l'Université", -4.3620, 15.2600, True, True),
    ("Chambre à partager à Lemba", 40, "USD", "chambre", "Lemba", "Quartier Salongo", -4.4180, 15.3200, False, False),
]
for t, p, c, k, com, lm, lat, lon, w, e in demo:
    db.add(Listing(landlord_id=landlord.id, title=t, price=p, currency=c, kind=k, commune=com,
                   landmark=lm, latitude=lat, longitude=lon, has_water=w, has_electricity=e,
                   description="Annonce de démonstration.", status="approved"))
db.commit()
print("OK (local) — admin: 0990000000 / admin1234 | bailleur: 0810000000 / bailleur123 | étudiant: 0820000000 / etudiant123")

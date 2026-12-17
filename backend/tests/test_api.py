import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app.models import User, University
from app.auth import hash_password
from app.routers import listings as listings_module
from app.utils import haversine_km, normalize_phone


@pytest.fixture()
def client(tmp_path, monkeypatch):
    # les photos des tests vont dans un dossier temporaire, pas dans backend/uploads
    monkeypatch.setattr(listings_module, "UPLOAD_DIR", tmp_path)

    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    db.add(User(name="Admin", phone=normalize_phone("0990000000"),
                password_hash=hash_password("admin1234"), role="admin"))
    db.add(University(name="Campus", latitude=-4.4286, longitude=15.3103))
    db.commit()

    def override():
        s = Session()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


def auth(client, phone, password):
    token = client.post("/auth/login", json={"phone": phone, "password": password}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def register(client, name, phone, role="student", password="secret12"):
    r = client.post("/auth/register", json={"name": name, "phone": phone, "password": password, "role": role})
    assert r.status_code == 200, r.text
    return auth(client, phone, password)


def png_bytes(size=(50, 50)):
    buf = io.BytesIO()
    Image.new("RGB", size, "red").save(buf, "PNG")
    return buf.getvalue()


def test_haversine():
    assert haversine_km(-4.4286, 15.3103, -4.4286, 15.3103) == 0
    assert 1 < haversine_km(-4.4286, 15.3103, -4.4210, 15.3200) < 2


def test_normalize_phone_all_formats_give_same_number():
    formats = ["0812345678", "081 234 5678", "243812345678", "+243 81 234 5678", "00243812345678"]
    assert {normalize_phone(f) for f in formats} == {"+243812345678"}


def test_register_and_login(client):
    r = client.post("/auth/register", json={"name": "Jean", "phone": "081 111 2222",
                                            "password": "secret12", "role": "landlord"})
    assert r.status_code == 200
    # même numéro écrit autrement : doit être refusé
    for dup in ("0811112222", "+243811112222", "243811112222"):
        assert client.post("/auth/register", json={"name": "Jean", "phone": dup,
                                                   "password": "secret12"}).status_code == 409
    assert client.post("/auth/login", json={"phone": "0811112222", "password": "faux"}).status_code == 401
    assert client.post("/auth/login", json={"phone": "+243 81 111 2222", "password": "secret12"}).status_code == 200


def test_register_rejects_invalid_phone_and_role(client):
    assert client.post("/auth/register", json={"name": "Jean", "phone": "12345678",
                                               "password": "secret12"}).status_code == 400
    assert client.post("/auth/register", json={"name": "Jean", "phone": "0811112222",
                                               "password": "secret12", "role": "admin"}).status_code == 400


def test_listing_moderation_flow(client):
    h = register(client, "Jean", "0811112222", role="landlord")
    r = client.post("/listings", headers=h, data={"title": "Chambre", "price": "50",
                    "commune": "Lemba", "latitude": "-4.42", "longitude": "15.31"})
    assert r.status_code == 201
    lid = r.json()["id"]
    assert r.json()["status"] == "pending"
    assert client.get("/listings").json() == []  # pas visible avant validation

    admin = auth(client, "0990000000", "admin1234")
    assert client.post(f"/admin/listings/{lid}/approve", headers=h).status_code == 403
    assert client.post(f"/admin/listings/{lid}/approve", headers=admin).status_code == 200

    items = client.get("/listings", params={"university_id": 1, "max_distance_km": 5}).json()
    assert len(items) == 1 and items[0]["distance_km"] is not None
    assert client.get("/listings", params={"max_price_usd": 10}).json() == []


def test_favorite_and_report(client):
    h = register(client, "Eve", "0822223333")
    admin = auth(client, "0990000000", "admin1234")
    lid = client.post("/listings", headers=admin, data={"title": "Studio", "price": "100",
                      "commune": "Limete"}).json()["id"]
    assert client.post(f"/listings/{lid}/favorite", headers=h).json()["is_favorite"] is True
    assert len(client.get("/listings/favorites", headers=h).json()) == 1
    assert client.post(f"/listings/{lid}/report", headers=h, json={"reason": "Fausse annonce"}).status_code == 201
    assert len(client.get("/admin/reports", headers=admin).json()) == 1


def test_cannot_favorite_pending_listing(client):
    """Régression : une annonce non validée ne doit jamais fuiter via les favoris."""
    landlord = register(client, "Jean", "0811112222", role="landlord")
    student = register(client, "Eve", "0822223333")
    lid = client.post("/listings", headers=landlord, data={"title": "Chambre", "price": "50",
                      "commune": "Lemba"}).json()["id"]
    assert client.post(f"/listings/{lid}/favorite", headers=student).status_code == 404
    assert client.get("/listings/favorites", headers=student).json() == []


def test_students_cannot_access_admin_or_publish(client):
    student = register(client, "Eve", "0822223333")
    assert client.get("/admin/pending", headers=student).status_code == 403
    assert client.get("/admin/pending").status_code == 401
    assert client.post("/listings", headers=student, data={"title": "x", "price": "5",
                       "commune": "Lemba"}).status_code == 403


def test_listing_validation(client):
    h = register(client, "Jean", "0811112222", role="landlord")
    base = {"title": "Chambre", "price": "50", "commune": "Lemba"}
    assert client.post("/listings", headers=h, data={**base, "kind": "villa"}).status_code == 400
    assert client.post("/listings", headers=h, data={**base, "price": "-5"}).status_code == 400
    assert client.post("/listings", headers=h, data={**base, "latitude": "95", "longitude": "15"}).status_code == 400
    assert client.post("/listings", headers=h, data={**base, "latitude": "-4.4"}).status_code == 400


def test_commune_filter_ignores_case(client):
    admin = auth(client, "0990000000", "admin1234")
    client.post("/listings", headers=admin, data={"title": "A", "price": "50", "commune": "Lemba"})
    client.post("/listings", headers=admin, data={"title": "B", "price": "60", "commune": "lemba"})
    assert len(client.get("/listings", params={"commune": "LEMBA"}).json()) == 2
    assert len(client.get("/communes").json()) == 1


def test_photo_upload_and_cleanup_on_delete(client, tmp_path):
    h = register(client, "Jean", "0811112222", role="landlord")
    files = [("photos", ("a.png", png_bytes(), "image/png"))]
    r = client.post("/listings", headers=h, data={"title": "Chambre", "price": "50", "commune": "Lemba"},
                    files=files)
    assert r.status_code == 201
    assert len(list(tmp_path.glob("*.jpg"))) == 1
    assert client.delete(f"/listings/{r.json()['id']}", headers=h).status_code == 204
    assert list(tmp_path.glob("*.jpg")) == []


def test_invalid_or_huge_photo_rejected_without_orphans(client, tmp_path, monkeypatch):
    h = register(client, "Jean", "0811112222", role="landlord")
    data = {"title": "Chambre", "price": "50", "commune": "Lemba"}
    # une bonne photo suivie d'une mauvaise : aucun fichier ne doit rester
    files = [("photos", ("a.png", png_bytes(), "image/png")),
             ("photos", ("b.png", b"pas une image", "image/png"))]
    assert client.post("/listings", headers=h, data=data, files=files).status_code == 400
    assert list(tmp_path.glob("*.jpg")) == []
    # photo trop lourde
    monkeypatch.setattr(listings_module, "MAX_PHOTO_BYTES", 100)
    big = [("photos", ("c.png", png_bytes((300, 300)), "image/png"))]
    assert client.post("/listings", headers=h, data=data, files=big).status_code == 413
    assert list(tmp_path.glob("*.jpg")) == []

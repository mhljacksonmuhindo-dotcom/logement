import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from .database import Base, engine
from .routers import users, listings, admin

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Kots — logements étudiants en RDC",
              description="API de recherche de logements (kots) près des campus.")

# En production : ALLOWED_ORIGINS=https://ton-site.vercel.app (plusieurs : séparés par des virgules)
origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "*").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])
app.mount("/uploads", StaticFiles(directory=listings.UPLOAD_DIR), name="uploads")

app.include_router(users.router)
app.include_router(listings.router)
app.include_router(admin.router)


@app.get("/")
def root():
    return {"app": "kots", "docs": "/docs"}

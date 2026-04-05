"""
Aninag Backend — FastAPI
Provides:
  - GET  /movies         → list all logged movies (READ)
  - POST /movies         → log a new movie (CREATE)
  - PUT  /movies/{id}    → update rating/status/notes (UPDATE)
  - DELETE /movies/{id}  → remove log entry (DELETE)
  - GET  /search?q=...   → TMDB search proxy (READ)
  - GET  /health         → health check for K8s probes
"""

import os
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import databases
import sqlalchemy
from sqlalchemy import MetaData, Table, Column, Integer, String, Float, Text, DateTime
import datetime

# ─── Config from environment (K8s ConfigMap / Secret) ─────────────────────────
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://aninag:aninag_secret@localhost:5432/aninag_db"
)
TMDB_API_KEY = os.environ.get("TMDB_API_KEY", "")
TMDB_BASE    = "https://api.themoviedb.org/3"

# ─── Database Setup ────────────────────────────────────────────────────────────
database = databases.Database(DATABASE_URL)
metadata = MetaData()

movies_table = Table(
    "movies", metadata,
    Column("id",          Integer, primary_key=True, autoincrement=True),
    Column("tmdb_id",     Integer, nullable=False),
    Column("title",       String(255), nullable=False),
    Column("year",        String(10)),
    Column("poster_path", String(255)),
    Column("tmdb_rating", String(10)),
    Column("status",      String(50), default="Watched"),
    Column("user_rating", Float, nullable=True),
    Column("notes",       Text, nullable=True),
    Column("created_at",  DateTime, default=datetime.datetime.utcnow),
)

engine = sqlalchemy.create_engine(DATABASE_URL)

# ─── FastAPI App ───────────────────────────────────────────────────────────────
app = FastAPI(title="Aninag API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Pydantic Schemas ──────────────────────────────────────────────────────────
class MovieCreate(BaseModel):
    tmdb_id:     int
    title:       str
    year:        Optional[str] = None
    poster_path: Optional[str] = None
    tmdb_rating: Optional[str] = None
    status:      Optional[str] = "Watched"
    user_rating: Optional[float] = None
    notes:       Optional[str] = None

class MovieUpdate(BaseModel):
    status:      Optional[str] = None
    user_rating: Optional[float] = None
    notes:       Optional[str] = None

# ─── Lifecycle ────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup():
    # Create tables if they don't exist
    metadata.create_all(engine)
    await database.connect()

@app.on_event("shutdown")
async def shutdown():
    await database.disconnect()

# ─── Health Check ─────────────────────────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "ok", "service": "aninag-backend"}

# ─── READ: List all movies ─────────────────────────────────────────────────────
@app.get("/movies")
async def list_movies():
    query = movies_table.select().order_by(movies_table.c.id.desc())
    rows = await database.fetch_all(query)
    return [dict(r) for r in rows]

# ─── CREATE: Log a movie ───────────────────────────────────────────────────────
@app.post("/movies", status_code=201)
async def create_movie(movie: MovieCreate):
    # Check for duplicate tmdb_id
    check = movies_table.select().where(movies_table.c.tmdb_id == movie.tmdb_id)
    existing = await database.fetch_one(check)
    if existing:
        raise HTTPException(status_code=409, detail="Movie already in your ledger.")

    query = movies_table.insert().values(
        tmdb_id     = movie.tmdb_id,
        title       = movie.title,
        year        = movie.year,
        poster_path = movie.poster_path,
        tmdb_rating = movie.tmdb_rating,
        status      = movie.status or "Watched",
        user_rating = movie.user_rating,
        notes       = movie.notes,
        created_at  = datetime.datetime.utcnow(),
    )
    new_id = await database.execute(query)
    created = await database.fetch_one(movies_table.select().where(movies_table.c.id == new_id))
    return dict(created)

# ─── UPDATE: Edit rating / status / notes ─────────────────────────────────────
@app.put("/movies/{movie_id}")
async def update_movie(movie_id: int, data: MovieUpdate):
    existing = await database.fetch_one(
        movies_table.select().where(movies_table.c.id == movie_id)
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Movie not found.")

    updates = {k: v for k, v in data.dict().items() if v is not None}
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update.")

    await database.execute(
        movies_table.update().where(movies_table.c.id == movie_id).values(**updates)
    )
    updated = await database.fetch_one(
        movies_table.select().where(movies_table.c.id == movie_id)
    )
    return dict(updated)

# ─── DELETE: Remove a log entry ───────────────────────────────────────────────
@app.delete("/movies/{movie_id}", status_code=204)
async def delete_movie(movie_id: int):
    existing = await database.fetch_one(
        movies_table.select().where(movies_table.c.id == movie_id)
    )
    if not existing:
        raise HTTPException(status_code=404, detail="Movie not found.")
    await database.execute(
        movies_table.delete().where(movies_table.c.id == movie_id)
    )
    return None

# ─── TMDB Search Proxy ────────────────────────────────────────────────────────
@app.get("/search")
async def search_tmdb(q: str):
    if not TMDB_API_KEY:
        raise HTTPException(status_code=503, detail="TMDB_API_KEY not configured.")
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{TMDB_BASE}/search/movie",
            params={"api_key": TMDB_API_KEY, "query": q, "language": "en-US", "page": 1},
            timeout=8.0,
        )
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail="TMDB request failed.")
    data = resp.json()
    return data.get("results", [])

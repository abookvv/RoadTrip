from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .db import Base, SessionLocal, engine
from .routers import auth, places, routes
from .seed import seed_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_if_empty(db)
    yield


app = FastAPI(title="РоадТрип API", version="0.1.0", lifespan=lifespan)

# для демо открыто всем, чтобы фронт с любого адреса мог ходить в API
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

app.include_router(auth.router)
app.include_router(places.router)
app.include_router(routes.router)


@app.get("/api/health", tags=["service"])
def health():
    return {"status": "ok"}

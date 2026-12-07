from fastapi import FastAPI
from app.core.config import settings
from app.db import Base, engine
from app.routers.products import router as products_router

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="A read-optimized REST API for an e-commerce product catalog.",
)
app.include_router(products_router, prefix="/api/v1")

@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}

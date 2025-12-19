from fastapi import FastAPI
from app.api.endpoints import router as url_router
from app.middleware.logging import add_logging_middleware
from app.db.session import engine

app = FastAPI(title="URL Shortener")

add_logging_middleware(app)

app.include_router(url_router)

@app.on_event("startup")
async def on_startup():
    async with engine.begin() as conn:
        print("Database connection pool initialized")

@app.on_event("shutdown")
async def on_shutdown():
    await engine.dispose()
    print("Database engine disposed, connection pool closed")

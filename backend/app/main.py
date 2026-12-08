import uvicorn
from fastapi import FastAPI

from app.api.router import api_router
from app.database.db import Base, engine
from app.settings import settings


Base.metadata.create_all(bind=engine)

app = FastAPI()

app.include_router(api_router)


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
    )
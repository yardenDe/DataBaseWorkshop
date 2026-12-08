from fastapi import APIRouter

from app.api.routes import data_mining, documents, expressions, groups, statistics, words


api_router = APIRouter()
api_router.include_router(documents.router)
api_router.include_router(words.router)
api_router.include_router(groups.router)
api_router.include_router(expressions.router)
api_router.include_router(statistics.router)
api_router.include_router(data_mining.router)

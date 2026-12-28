from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db.session import engine

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/live")
async def liveness_check() -> dict[str, str]:
    return {"status": "alive"}


@router.get("/ready")
async def readiness_check(request: Request):
    checks = {
        "database": "unavailable",
        "redis": "unavailable",
    }

    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        checks["database"] = "available"
    except (SQLAlchemyError, OSError, TimeoutError):
        pass

    try:
        redis_client = request.app.state.redis
        await redis_client.ping()
        checks["redis"] = "available"
    except (RedisError, OSError, TimeoutError):
        pass

    if all(status == "available" for status in checks.values()):
        return {
            "status": "ready",
            "checks": checks,
        }

    return JSONResponse(
        status_code=503,
        content={
            "status": "not_ready",
            "checks": checks,
        },
    )

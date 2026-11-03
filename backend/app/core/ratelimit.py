import time
from typing import Callable

from fastapi import Depends, HTTPException

from app.core.deps import get_current_user
from app.core.redis import get_redis
from app.db.models import User


async def allowed(name: str, ident: int, limit: int, window_sec: int) -> bool:
    """Redis'dagi qat'iy oyna hisoblagichi. Redis ishlamasa — ruxsat beradi (xizmat to'xtab qolmasin)."""
    bucket = int(time.time() // window_sec)
    key = f"rl:{name}:{ident}:{bucket}"
    try:
        r = get_redis()
        count = await r.incr(key)
        if count == 1:
            await r.expire(key, window_sec)
        return count <= limit
    except Exception:
        return True


def rate_limit(name: str, limit: int, window_sec: int = 60) -> Callable:
    """FastAPI dependency: foydalanuvchi bo'yicha cheklov (AI xarajatini himoya qiladi)."""

    async def dep(user: User = Depends(get_current_user)) -> None:
        if not await allowed(name, user.id, limit, window_sec):
            raise HTTPException(status_code=429, detail="Juda ko'p so'rov. Bir daqiqadan keyin urinib ko'ring.")

    return dep

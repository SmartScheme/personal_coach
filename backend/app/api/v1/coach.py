from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.handlers.coach import MAX_STUDENTS, coach_link, students_of
from app.core.database import get_db
from app.core.deps import get_current_user, pro_active
from app.db.models import User

router = APIRouter()


@router.get("/students")
async def list_students(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Trener kabineti: shogirdlar, ularning olovi va oxirgi faolligi."""
    if not user.is_coach:
        raise HTTPException(status_code=403, detail="Coach cabinet is not enabled. Send /coach to the bot.")
    now = datetime.now(timezone.utc)
    students = await students_of(db, user)
    return {
        "invite_link": coach_link(user.coach_code),
        "max_students": MAX_STUDENTS,
        "students": [
            {
                "name": s.full_name or s.username or str(s.tg_id),
                "username": s.username,
                "streak": s.current_streak_days,
                "days_since_active": (now - s.streak_last_date).days if s.streak_last_date else None,
                "is_pro": pro_active(s),
                "tier": s.athlete_tier.value,
            }
            for s in students
        ],
    }

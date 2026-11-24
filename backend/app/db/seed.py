from app.core.database import async_session_maker
from app.db.models import Archetype, Exercise
from app.db.seed_data import INITIAL_ARCHETYPES, INITIAL_EXERCISES
from app.db.seed_exercises_extra import ARCHETYPE_RENAMES, EXTRA_ARCHETYPES, EXTRA_EXERCISES
from app.db.seed_exercises_more import MORE_EXERCISES


async def seed_reference_data() -> None:
    """Qahramonlar va mashqlar bazasini idempotent yuklaydi (merge = mavjud bo'lsa yangilaydi)."""
    async with async_session_maker() as session:
        for row in INITIAL_ARCHETYPES + EXTRA_ARCHETYPES:
            await session.merge(Archetype(**{**row, **ARCHETYPE_RENAMES.get(row["id"], {})}))
        for row in INITIAL_EXERCISES + EXTRA_EXERCISES + MORE_EXERCISES:
            await session.merge(Exercise(**row))
        await session.commit()

from app.db.seed_data import INITIAL_ARCHETYPES, INITIAL_EXERCISES
from app.db.seed_exercises_extra import ARCHETYPE_RENAMES, EXTRA_ARCHETYPES, EXTRA_EXERCISES


def test_exercise_names_never_reuse_physique_names():
    # Regressiya: matn almashtirishda "Gantel bilan qiya jim" mashqi "Klassik estetika" bo'lib qolgan edi
    physique = {
        r[k] for r in INITIAL_ARCHETYPES + EXTRA_ARCHETYPES + list(ARCHETYPE_RENAMES.values()) for k in ("name_uz", "name_ru", "name_en") if k in r
    }
    clashes = [(e["id"], e[k]) for e in INITIAL_EXERCISES + EXTRA_EXERCISES for k in ("name_uz", "name_ru", "name_en") if e[k] in physique]
    assert clashes == []

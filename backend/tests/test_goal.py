import asyncio
from types import SimpleNamespace

from app.services import ai_goal
from app.services.ai_goal import GoalResult, apply_goal, infer_goal


def _client(parsed):
    msg = SimpleNamespace(parsed=parsed)
    parse = lambda **kw: asyncio.sleep(0, SimpleNamespace(choices=[SimpleNamespace(message=msg)]))  # noqa: E731
    return SimpleNamespace(beta=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(parse=parse))))


def test_infer_goal_sanitizes_ai_output(monkeypatch):
    bad = GoalResult(archetype_id="made_up", focus_muscles=["lats", "lats", "wings", "abs"], summary="x" * 900)
    monkeypatch.setattr(ai_goal, "get_ai_client", lambda: _client(bad))
    res = asyncio.run(infer_goal("some character", None))
    assert res.archetype_id == "cbum_classic"  # noma'lum id xavfsiz standartga tushadi
    assert res.focus_muscles == ["lats", "abs"]
    assert len(res.summary) == 400


def test_apply_goal_sets_archetype_and_keeps_profile():
    user = SimpleNamespace(archetype_id=None, ai_profile={"goal": "muscle"})
    apply_goal(user, GoalResult(archetype_id="baki_hanma", focus_muscles=["abs"], summary="s"), "Baki", False)
    assert user.archetype_id == "baki_hanma"
    assert user.ai_profile["goal"] == "muscle"
    assert user.ai_profile["inspiration"]["focus_muscles"] == ["abs"]

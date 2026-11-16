"""Do'st taklifi va lifecycle xabarlarining sof mantig'i (bazasiz)."""
from app.services.referral import _progress, parse_arg
from app.services.scheduler import pick_lifecycle


def test_parse_arg_only_accepts_ref_ids():
    assert parse_arg("ref_42") == 42
    assert parse_arg("ref_") is None and parse_arg("ref_x1") is None and parse_arg("coach_42") is None and parse_arg("") is None


def test_progress_one_friend_per_reward():
    assert _progress(1, 0) == 1  # mukofot hali berilmagan do'st
    assert _progress(3, 3) == 0  # hamma do'st uchun mukofot berilgan
    assert _progress(2, 3) == 0  # do'st hisobini o'chirgan bo'lsa ham manfiy bo'lmaydi


def test_pick_lifecycle_priorities():
    assert pick_lifecycle(1.0, 0, None, True) == "first_workout"
    assert pick_lifecycle(0.3, 0, None, True) is None  # endigina sozlagan — bezovta qilinmaydi
    assert pick_lifecycle(10, 5, 6.0, True) == "comeback"
    assert pick_lifecycle(10, 5, 1.0, True) == "invite"
    assert pick_lifecycle(10, 5, 1.0, False) is None  # mukofot limiti tugagan
    assert pick_lifecycle(1.5, 0, None, False) == "first_workout"

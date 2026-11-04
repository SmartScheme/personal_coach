from datetime import datetime, timedelta, timezone
from io import BytesIO
from types import SimpleNamespace

from PIL import Image

from app.api.v1.body import CHECKIN_DAYS, checkin_state
from app.services.nutrition_targets import apply_targets
from app.services.photos import AVATAR_PX, normalize_jpeg


def test_normalize_strips_exif_and_resizes():
    buf = BytesIO()
    exif = Image.Exif()
    exif[0x010F] = "SecretCam"
    Image.new("RGB", (3000, 2000)).save(buf, "JPEG", exif=exif.tobytes())
    out = Image.open(BytesIO(normalize_jpeg(buf.getvalue(), AVATAR_PX)))
    assert max(out.size) == AVATAR_PX
    assert len(out.getexif()) == 0


def test_checkin_due_after_period():
    now = datetime.now(timezone.utc)
    assert checkin_state([])["due"] is True and checkin_state([])["has_baseline"] is False
    fresh = checkin_state([now - timedelta(days=3)])
    assert fresh["due"] is False and fresh["days_left"] in (CHECKIN_DAYS - 4, CHECKIN_DAYS - 3)
    assert checkin_state([now - timedelta(days=CHECKIN_DAYS + 1)])["due"] is True


def test_apply_targets_follows_weight_and_goal():
    u = SimpleNamespace(height_cm=180, weight_kg=80, age=25, archetype_id=None, ai_profile={"goal": "recomp", "sex": "male"},
                        target_kcal=0, target_protein_g=0, target_carbs_g=0, target_fats_g=0)
    assert apply_targets(u)
    heavy_kcal = u.target_kcal
    u.weight_kg = 70
    apply_targets(u)
    assert u.target_kcal < heavy_kcal and u.target_protein_g > 0
    assert apply_targets(SimpleNamespace(height_cm=None, weight_kg=70, age=20)) is False

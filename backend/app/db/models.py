from datetime import datetime, timezone
from enum import Enum
from typing import Optional, List, Dict, Any
from sqlalchemy import (
    BigInteger, String, Integer, Float, Boolean, 
    ForeignKey, DateTime, Text, LargeBinary, Enum as SQLEnum
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _now() -> datetime:
    """Vaqt zonasi bilan (UTC): baza zonasi UTC bo'lmasa ham vaqt siljimasin."""
    return datetime.now(timezone.utc)

class Base(DeclarativeBase):
    pass

# --- ENUMLAR ---
class AthleteTier(str, Enum):
    ROOKIE = "rookie"      # 0-6 oy tajriba (Easy=4, Survival=7 mashq)
    WARRIOR = "warrior"    # 6-24 oy tajriba (Easy=5, Survival=8 mashq)
    TITAN = "titan"        # 2+ yil haqiqiy kachok (Easy=6, Middle=7, Hard=8, Survival=10 mashq)

class DifficultyMode(str, Enum):
    EASY = "easy"          # Active Pump & Recovery (6 ta mashq)
    MIDDLE = "middle"      # Full Hypertrophy (7 ta mashq)
    HARD = "hard"          # Heavy Overload & Slow Eccentric (8 ta mashq)
    SURVIVAL = "survival"  # Berserk: Superset + Drop-set + Rest-Pause (10 ta mashq)

class SubscriptionTier(str, Enum):
    FREE = "free"
    TRIAL = "trial"
    PRO = "pro"
    ELITE = "elite"

class RegionCode(str, Enum):
    UZ = "UZ"
    CIS = "CIS"
    GLOBAL = "GLOBAL"

class UnitSystem(str, Enum):
    METRIC = "metric"       # kg, cm
    IMPERIAL = "imperial"   # lbs, inch

# --- 1. FOYDALANUVCHI PROFILI ---
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[Optional[str]] = mapped_column(String(64))
    full_name: Mapped[str] = mapped_column(String(128), default="")
    lang: Mapped[str] = mapped_column(String(5), default="uz")  # uz, ru, en
    region: Mapped[RegionCode] = mapped_column(SQLEnum(RegionCode), default=RegionCode.UZ)
    unit_system: Mapped[UnitSystem] = mapped_column(SQLEnum(UnitSystem), default=UnitSystem.METRIC)

    # Foydalanuvchi darajasi va mashq rejimi
    athlete_tier: Mapped[AthleteTier] = mapped_column(
        SQLEnum(AthleteTier), default=AthleteTier.TITAN
    )
    preferred_mode: Mapped[DifficultyMode] = mapped_column(
        SQLEnum(DifficultyMode), default=DifficultyMode.MIDDLE
    )

    # Hero / Archetype & Gamification
    archetype_id: Mapped[Optional[str]] = mapped_column(ForeignKey("archetypes.id"), nullable=True)
    hero_match_pct: Mapped[int] = mapped_column(Integer, default=0)
    rpg_rank: Mapped[str] = mapped_column(String(32), default="Novice")
    xp_points: Mapped[int] = mapped_column(Integer, default=0)

    # Retention & Habit Loops (Duolingo Striklar va Mixlash)
    current_streak_days: Mapped[int] = mapped_column(Integer, default=0)
    longest_streak_days: Mapped[int] = mapped_column(Integer, default=0)
    streak_last_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    streak_freezes_left: Mapped[int] = mapped_column(Integer, default=2)

    # Dinamik Maqsad Turi (Statik 8 hafta emas)
    goal_type: Mapped[str] = mapped_column(String(32), default="recomp")  # cut, recomp, strength_peak, hybrid_fighter
    last_muscle_train_dates: Mapped[dict] = mapped_column(JSONB, default=dict) # {"chest": "2026-11-01", "lats": "..."}

    # AI Onboarding & Antropometriya
    is_onboarded: Mapped[bool] = mapped_column(Boolean, default=False)
    height_cm: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    weight_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    age: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    ai_profile: Mapped[dict] = mapped_column(JSONB, default=dict)
    # {"goal": "recomp", "injuries": ["lower_back"], "days_per_week": 4, "combat_sport": "muay_thai", "equipment": "full_gym"}

    # Kunlik KBJU va Bio-Stack
    target_kcal: Mapped[int] = mapped_column(Integer, default=2400)
    target_protein_g: Mapped[int] = mapped_column(Integer, default=170)
    target_carbs_g: Mapped[int] = mapped_column(Integer, default=230)
    target_fats_g: Mapped[int] = mapped_column(Integer, default=70)
    creatine_reminder_time: Mapped[Optional[str]] = mapped_column(String(10), default="09:00")

    # Muscle Recovery Heatmap (2D/3D tana charchoq holati)
    # {"chest": {"fatigue": 80, "updated_at": "..."}, "lats": {"fatigue": 15, ...}}
    muscle_fatigue_state: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Monetizatsiya
    subscription_tier: Mapped[SubscriptionTier] = mapped_column(
        SQLEnum(SubscriptionTier), default=SubscriptionTier.FREE
    )
    is_pro: Mapped[bool] = mapped_column(Boolean, default=False)
    trial_used: Mapped[bool] = mapped_column(Boolean, default=False)
    pro_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    coach_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)  # B2B trenerga biriktirilgan bo'lsa (trenerning tg_id si)
    is_coach: Mapped[bool] = mapped_column(Boolean, default=False)
    coach_code: Mapped[Optional[str]] = mapped_column(String(12), unique=True, nullable=True)  # shogirdlar havolasi uchun
    # Do'st taklifi: kim taklif qilgan (users.id) va "1 do'st = 3 kun PRO" mukofoti necha marta berilgan
    referred_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    referral_rewards: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    timezone: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)  # telefon IANA zonasi; None -> settings.TIMEZONE

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    # Relationships
    body_scans: Mapped[List["BodyScan"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    workout_sessions: Mapped[List["WorkoutSession"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    meal_logs: Mapped[List["MealLog"]] = relationship(back_populates="user", cascade="all, delete-orphan")


# --- 2. TANA MAQSADLARI (archetype): atletik V-shakl, kuch va massa, funksional jangchi, klassik estetika, quruq relyef, qum soati, tonusli ---
class Archetype(Base):
    __tablename__ = "archetypes"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)  # "toji_fushiguro", "baki_hanma", "guts_berserk"
    name_uz: Mapped[str] = mapped_column(String(100))
    name_ru: Mapped[str] = mapped_column(String(100))
    name_en: Mapped[str] = mapped_column(String(100))
    title_uz: Mapped[str] = mapped_column(String(150))
    avatar_url: Mapped[str] = mapped_column(String(255))
    target_body_fat_pct: Mapped[float] = mapped_column(Float)  # Masalan: 10.5
    
    # Anatomik urg'u beriladigan mushaklar
    focus_muscles: Mapped[list] = mapped_column(JSONB)  # ["lats", "side_delts", "upper_chest", "abs"]
    training_style: Mapped[str] = mapped_column(String(64))  # "explosive_hybrid", "powerbuilding"
    diet_strategy: Mapped[str] = mapped_column(String(64))   # "lean_recomp", "mass_surplus"


# --- 3. AI BODY SCAN TARIXI ---
class ProgressPhoto(Base):
    """Foydalanuvchi roziligi bilan saqlanadigan rasmlar: profil rasmi yoki oldin/keyin progress rasmi."""
    __tablename__ = "progress_photos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(16))  # avatar | progress
    image: Mapped[bytes] = mapped_column(LargeBinary)
    weight_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    scan_id: Mapped[Optional[int]] = mapped_column(ForeignKey("body_scans.id", ondelete="SET NULL"), nullable=True)
    comparison: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class BodyScan(Base):
    __tablename__ = "body_scans"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    
    estimated_bf_min: Mapped[float] = mapped_column(Float)
    estimated_bf_max: Mapped[float] = mapped_column(Float)
    somatotype: Mapped[str] = mapped_column(String(64))
    
    strong_muscles: Mapped[list] = mapped_column(JSONB, default=list)  # ["biceps", "front_delts"]
    lagging_muscles: Mapped[list] = mapped_column(JSONB, default=list) # ["upper_chest", "rear_delts", "lats"]
    posture_issues: Mapped[list] = mapped_column(JSONB, default=list)  # ["rounded_shoulders", "anterior_pelvic_tilt"]
    
    hero_match_pct: Mapped[int] = mapped_column(Integer, default=0)
    ai_feedback_uz: Mapped[str] = mapped_column(Text)
    ai_feedback_ru: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ai_feedback_en: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    user: Mapped["User"] = relationship(back_populates="body_scans")


# --- 4. MASHQLAR BAZASI (Animatsiyalar va 1-Tap O'rinbosarlar) ---
class Exercise(Base):
    __tablename__ = "exercises"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # "incline_db_press"
    name_uz: Mapped[str] = mapped_column(String(150))
    name_ru: Mapped[str] = mapped_column(String(150))
    name_en: Mapped[str] = mapped_column(String(150))

    is_compound: Mapped[bool] = mapped_column(Boolean, default=True)  # True bo'lsa Warm-up setlar avtomat qo'shiladi
    primary_muscle: Mapped[str] = mapped_column(String(40), index=True)  # "upper_chest", "lats"
    secondary_muscles: Mapped[list] = mapped_column(JSONB, default=list)
    equipment: Mapped[str] = mapped_column(String(40))  # "barbell", "dumbbell", "cable", "machine", "bodyweight"
    spinal_load: Mapped[str] = mapped_column(String(16), default="low")  # "low", "medium", "high"
    
    video_webm_url: Mapped[str] = mapped_column(String(255))  # Cloudflare R2 CDN WebM
    
    cues_uz: Mapped[list] = mapped_column(JSONB)  # ["1. Kuraklarni birlashtir", "2. 45 gradusda tushir"]
    cues_ru: Mapped[list] = mapped_column(JSONB)
    cues_en: Mapped[list] = mapped_column(JSONB)

    # 1-Tap almashtirish uchun muqobil mashqlar:
    # [{"id": "incline_machine_press", "weight_ratio": 1.15}]
    swap_options: Mapped[list] = mapped_column(JSONB, default=list)


# --- 5. MASHG'ULOT SESSIYALARI VA SETLAR KUNDALIGI ---
class WorkoutSession(Base):
    __tablename__ = "workout_sessions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    mode_used: Mapped[DifficultyMode] = mapped_column(SQLEnum(DifficultyMode))
    total_exercises: Mapped[int] = mapped_column(Integer)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    # [{"exercise_id": "incline_db_press", "warmup_sets": [...], "working_sets": [{"weight": 40, "reps": 8, "rpe": 9, "is_dropset": false, "done": true}]}]
    exercises_log: Mapped[list] = mapped_column(JSONB, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    user: Mapped["User"] = relationship(back_populates="workout_sessions")


# --- 6. OVQATLANISH VA KBJU KUNDALIGI ---
class MealLog(Base):
    __tablename__ = "meal_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    dish_name: Mapped[str] = mapped_column(String(200))
    source_type: Mapped[str] = mapped_column(String(20))  # "photo_ai", "voice_ai", "manual"
    
    kcal: Mapped[int] = mapped_column(Integer)
    protein_g: Mapped[float] = mapped_column(Float)
    carbs_g: Mapped[float] = mapped_column(Float)
    fats_g: Mapped[float] = mapped_column(Float)
    
    ai_comment: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    logged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    user: Mapped["User"] = relationship(back_populates="meal_logs")


# --- 7. RPG 1v1 DUEL VA GEYMIFIKATSIYA ---
class GymDuel(Base):
    __tablename__ = "gym_duels"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    challenger_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    opponent_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    duration_days: Mapped[int] = mapped_column(Integer, default=30)
    challenger_score: Mapped[int] = mapped_column(Integer, default=0)
    opponent_score: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="active")  # active, completed
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


# --- 8. TO'LOV BUYURTMALARI (Payme Merchant API tranzaksiyalari bilan) ---
class PaymentOrder(Base):
    __tablename__ = "payment_orders"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    # Hisob o'chirilsa ham to'lov yozuvi buxgalteriya va Payme so'rovlari uchun anonim holda qoladi
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    provider: Mapped[str] = mapped_column(String(16), default="payme")
    amount_tiyin: Mapped[int] = mapped_column(BigInteger)  # 1 so'm = 100 tiyin
    state: Mapped[str] = mapped_column(String(16), default="pending")  # pending, paid, cancelled
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    # Payme tranzaksiyasi (vaqtlar: millisekund, Payme protokoli bo'yicha)
    payme_id: Mapped[Optional[str]] = mapped_column(String(32), unique=True, nullable=True)
    payme_state: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 1, 2, -1, -2
    payme_create_time: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    payme_perform_time: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    payme_cancel_time: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    payme_reason: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CvaEpisode(Base):
    __tablename__ = "cva_episodes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    episode_number: Mapped[int] = mapped_column(Integer, unique=True, index=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    title_vi: Mapped[str] = mapped_column(String(200), nullable=False)
    title_en: Mapped[str] = mapped_column(String(200), nullable=False)
    theme_vi: Mapped[str] = mapped_column(String(220), default="")
    theme_en: Mapped[str] = mapped_column(String(220), default="")
    cover_image_url: Mapped[str] = mapped_column(String(300), default="/images/cva_bot_hero.jpg")
    linked_stem_slug: Mapped[str] = mapped_column(String(80), default="model_07_water_cycle")
    linked_badge_code: Mapped[str] = mapped_column(String(60), default="cva_explorer")
    comic_panels_json: Mapped[str] = mapped_column(Text, default="[]")
    film_scenes_json: Mapped[str] = mapped_column(Text, default="[]")
    film_duration_sec: Mapped[int] = mapped_column(Integer, default=210)
    key_takeaway_vi: Mapped[str] = mapped_column(Text, default="")
    key_takeaway_en: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class CvaEpisodeProgress(Base):
    __tablename__ = "cva_episode_progress"
    __table_args__ = (UniqueConstraint("user_id", "episode_id", name="uq_cva_user_episode"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    episode_id: Mapped[int] = mapped_column(ForeignKey("cva_episodes.id"), index=True)
    episode_number: Mapped[int] = mapped_column(Integer, nullable=False)
    comic_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    film_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    sim_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class CvaMission(Base):
    __tablename__ = "cva_missions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    episode_id: Mapped[int] = mapped_column(ForeignKey("cva_episodes.id"), index=True)
    episode_number: Mapped[int] = mapped_column(Integer, index=True)
    mission_order: Mapped[int] = mapped_column(Integer, index=True)  # 1..24
    mission_type: Mapped[str] = mapped_column(String(40), default="survey")  # survey | experiment | action
    title_vi: Mapped[str] = mapped_column(String(220), nullable=False)
    title_en: Mapped[str] = mapped_column(String(220), nullable=False)
    guide_vi: Mapped[str] = mapped_column(Text, default="")
    guide_en: Mapped[str] = mapped_column(Text, default="")
    expected_evidence_vi: Mapped[str] = mapped_column(String(250), default="")
    reward_points: Mapped[int] = mapped_column(Integer, default=40)
    suggested_water_liters: Mapped[float] = mapped_column(Float, default=20.0)
    water_saving_type: Mapped[str] = mapped_column(String(40), default="measured")


class CvaMissionSubmission(Base):
    __tablename__ = "cva_mission_submissions"
    __table_args__ = (UniqueConstraint("user_id", "mission_id", name="uq_cva_user_mission"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    mission_id: Mapped[int] = mapped_column(ForeignKey("cva_missions.id"), index=True)
    report_text: Mapped[str] = mapped_column(Text, default="")
    photo_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    video_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    water_saved_liters: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(30), default="pending", index=True)  # pending | approved | needs_revision | rejected
    teacher_feedback: Mapped[str] = mapped_column(Text, default="")
    awarded_points: Mapped[int] = mapped_column(Integer, default=0)
    points_locked: Mapped[bool] = mapped_column(Boolean, default=False)
    reviewed_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class CvaKnowledgeCard(Base):
    __tablename__ = "cva_knowledge_cards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    term_en: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    ipa: Mapped[str] = mapped_column(String(120), default="")
    term_vi: Mapped[str] = mapped_column(String(150), nullable=False)
    topic_group: Mapped[str] = mapped_column(String(60), index=True)  # water_cycle | filtration_chem | plant_bio | body_health | eco_stem
    episode_number: Mapped[int] = mapped_column(Integer, default=1)
    core_science_vi: Mapped[str] = mapped_column(Text, default="")
    core_science_en: Mapped[str] = mapped_column(Text, default="")
    application_prompt_vi: Mapped[str] = mapped_column(Text, default="")
    application_prompt_en: Mapped[str] = mapped_column(Text, default="")
    linked_stem_slug: Mapped[str] = mapped_column(String(80), default="model_01_rainwater")
    is_approved: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)


class CvaCardMastery(Base):
    __tablename__ = "cva_card_mastery"
    __table_args__ = (UniqueConstraint("user_id", "card_id", name="uq_cva_user_card"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    card_id: Mapped[int] = mapped_column(ForeignKey("cva_knowledge_cards.id"), index=True)
    mastered: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

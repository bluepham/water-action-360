from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# 1. schools
class School(Base):
    __tablename__ = "schools"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    province: Mapped[str] = mapped_column(String(120), nullable=False)
    district: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    classrooms = relationship("Classroom", back_populates="school")


# 2. classrooms
class Classroom(Base):
    __tablename__ = "classrooms"
    __table_args__ = (UniqueConstraint("school_id", "name", name="uq_school_classroom"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"), index=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    grade_level: Mapped[str] = mapped_column(String(30), nullable=False)
    teacher_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    water_goal_liters: Mapped[float] = mapped_column(Float, default=5000.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    school = relationship("School", back_populates="classrooms")


# 3. users
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="student", index=True)  # student | teacher | admin
    avatar_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    preferred_lang: Mapped[str] = mapped_column(String(10), default="vi")
    preferred_voice: Mapped[str] = mapped_column(String(60), default="Mai Anh")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    student_profile = relationship("StudentProfile", back_populates="user", uselist=False)
    teacher_profile = relationship("TeacherProfile", back_populates="user", uselist=False)


# 4. student_profiles
class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"), index=True)
    classroom_id: Mapped[int] = mapped_column(ForeignKey("classrooms.id"), index=True)
    class_name: Mapped[str] = mapped_column(String(50))
    grade_level: Mapped[str] = mapped_column(String(30))
    school_name: Mapped[str] = mapped_column(String(200))
    province: Mapped[str] = mapped_column(String(120))
    school_code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    total_green_points: Mapped[int] = mapped_column(Integer, default=0)
    current_level: Mapped[str] = mapped_column(String(80), default="Mầm xanh")
    completed_activities_count: Mapped[int] = mapped_column(Integer, default=0)
    streak_days: Mapped[int] = mapped_column(Integer, default=0)
    last_activity_date: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    passport_code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    user = relationship("User", back_populates="student_profile")


# 5. teacher_profiles
class TeacherProfile(Base):
    __tablename__ = "teacher_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    school_id: Mapped[Optional[int]] = mapped_column(ForeignKey("schools.id"), nullable=True)
    subject: Mapped[str] = mapped_column(String(120), default="Khoa học Tự nhiên & STEM")
    title: Mapped[str] = mapped_column(String(120), default="Giáo viên phụ trách STEM")
    province: Mapped[str] = mapped_column(String(120), default="TP. Hồ Chí Minh")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    user = relationship("User", back_populates="teacher_profile")


# 6. activities
class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    school_id: Mapped[Optional[int]] = mapped_column(ForeignKey("schools.id"), index=True, nullable=True)
    classroom_id: Mapped[Optional[int]] = mapped_column(ForeignKey("classrooms.id"), index=True, nullable=True)
    category: Mapped[str] = mapped_column(String(60), index=True)  # 1..10 groups
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    objective: Mapped[str] = mapped_column(Text, default="")
    performed_at: Mapped[str] = mapped_column(String(40), default="")
    location_name: Mapped[str] = mapped_column(String(220), default="")
    team_name: Mapped[str] = mapped_column(String(180), default="")
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    before_image_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    after_image_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    video_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    quantitative_result: Mapped[str] = mapped_column(String(250), default="")
    trash_collected_kg: Mapped[float] = mapped_column(Float, default=0.0)
    water_saved_liters: Mapped[float] = mapped_column(Float, default=0.0)
    water_saving_type: Mapped[str] = mapped_column(String(40), default="measured")  # measured | estimated | rainwater | reused
    measurement_method: Mapped[str] = mapped_column(Text, default="")
    formula_inputs_json: Mapped[str] = mapped_column(Text, default="{}")
    self_evaluation: Mapped[str] = mapped_column(Text, default="")
    adult_supervised: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[str] = mapped_column(String(30), default="pending", index=True)  # pending | approved | needs_revision | rejected
    awarded_points: Mapped[int] = mapped_column(Integer, default=0)
    points_locked: Mapped[bool] = mapped_column(Boolean, default=False)  # Prevents double-credit on repeated approvals
    likes_count: Mapped[int] = mapped_column(Integer, default=0)
    comments_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


# 7. activity_evidence
class ActivityEvidence(Base):
    __tablename__ = "activity_evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), index=True)
    media_type: Mapped[str] = mapped_column(String(30), default="image")  # before_image | after_image | video | document
    file_url: Mapped[str] = mapped_column(String(300), nullable=False)
    caption: Mapped[str] = mapped_column(String(250), default="")
    exif_stripped: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 8. activity_reviews
class ActivityReview(Base):
    __tablename__ = "activity_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), index=True)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    decision: Mapped[str] = mapped_column(String(30))  # approved | needs_revision | rejected
    comment: Mapped[str] = mapped_column(Text, default="")
    adjusted_water_liters: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    adjusted_trash_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    adjustment_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    points_granted: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 9. indicator_types
class IndicatorType(Base):
    __tablename__ = "indicator_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    name_vi: Mapped[str] = mapped_column(String(180), nullable=False)
    name_en: Mapped[str] = mapped_column(String(180), nullable=False)
    category: Mapped[str] = mapped_column(String(50), default="ph")  # ph | litmus | natural | multi | custom_yellow
    description_vi: Mapped[str] = mapped_column(Text, default="")
    description_en: Mapped[str] = mapped_column(Text, default="")
    read_wait_seconds: Mapped[int] = mapped_column(Integer, default=15)
    requires_custom_calibration: Mapped[bool] = mapped_column(Boolean, default=False)
    supported_parameters_json: Mapped[str] = mapped_column(Text, default='["pH"]')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 10. calibration_profiles
class CalibrationProfile(Base):
    __tablename__ = "calibration_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    indicator_type_id: Mapped[int] = mapped_column(ForeignKey("indicator_types.id"), index=True)
    version_code: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    illuminant_note: Mapped[str] = mapped_column(String(180), default="D65 / Ánh sáng trắng tự nhiên + Thẻ trắng chuẩn")
    reference_image_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_illustrative: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 11. calibration_colors
class CalibrationColor(Base):
    __tablename__ = "calibration_colors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("calibration_profiles.id", ondelete="CASCADE"), index=True)
    parameter_name: Mapped[str] = mapped_column(String(50), default="pH")
    numeric_value: Mapped[float] = mapped_column(Float, nullable=False)
    range_label: Mapped[str] = mapped_column(String(60), nullable=False)
    environment_vi: Mapped[str] = mapped_column(String(120), default="")
    environment_en: Mapped[str] = mapped_column(String(120), default="")
    hex_color: Mapped[str] = mapped_column(String(12), nullable=False)
    r: Mapped[int] = mapped_column(Integer, nullable=False)
    g: Mapped[int] = mapped_column(Integer, nullable=False)
    b: Mapped[int] = mapped_column(Integer, nullable=False)
    lab_l: Mapped[float] = mapped_column(Float, nullable=False)
    lab_a: Mapped[float] = mapped_column(Float, nullable=False)
    lab_b: Mapped[float] = mapped_column(Float, nullable=False)


# 12. water_samples
class WaterSample(Base):
    __tablename__ = "water_samples"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sample_code: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    water_source_type: Mapped[str] = mapped_column(String(60), index=True)  # tap, well, rain, pond, lake, river, pre_treat, post_treat, lab_solution
    location_name: Mapped[str] = mapped_column(String(220), default="")
    province: Mapped[str] = mapped_column(String(120), default="")
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    temperature_c: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    paired_before_sample_id: Mapped[Optional[int]] = mapped_column(ForeignKey("water_samples.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 13. water_analysis_results
class WaterAnalysisResult(Base):
    __tablename__ = "water_analysis_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    sample_id: Mapped[int] = mapped_column(ForeignKey("water_samples.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    indicator_type_id: Mapped[int] = mapped_column(ForeignKey("indicator_types.id"), index=True)
    calibration_profile_id: Mapped[int] = mapped_column(ForeignKey("calibration_profiles.id"))
    raw_image_url: Mapped[str] = mapped_column(String(300))
    processed_image_url: Mapped[str] = mapped_column(String(300))
    detection_method: Mapped[str] = mapped_column(String(80), default="OpenCV_WB_CIEDE2000")
    roi_json: Mapped[str] = mapped_column(Text, default="{}")
    quality_status: Mapped[str] = mapped_column(String(30), default="accepted")  # accepted | rejected
    quality_score: Mapped[float] = mapped_column(Float, default=0.0)
    quality_flags_json: Mapped[str] = mapped_column(Text, default="[]")
    hex_color: Mapped[str] = mapped_column(String(12), default="#000000")
    rgb_json: Mapped[str] = mapped_column(String(60), default="[0,0,0]")
    hsv_json: Mapped[str] = mapped_column(String(80), default="[0,0,0]")
    lab_json: Mapped[str] = mapped_column(String(80), default="[0,0,0]")
    nearest_swatch_label: Mapped[str] = mapped_column(String(80), default="")
    nearest_swatch_hex: Mapped[str] = mapped_column(String(12), default="")
    delta_e_2000: Mapped[float] = mapped_column(Float, default=99.0)
    second_delta_e_2000: Mapped[float] = mapped_column(Float, default=99.0)
    estimated_ph: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    estimated_ph_range: Mapped[str] = mapped_column(String(60), default="")
    multi_pad_results_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence_level: Mapped[str] = mapped_column(String(40), default="medium")
    scientific_explanation_vi: Mapped[str] = mapped_column(Text, default="")
    scientific_explanation_en: Mapped[str] = mapped_column(Text, default="")
    retest_guidance_vi: Mapped[str] = mapped_column(Text, default="")
    reference_meter_ph: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # Teacher ground-truth pH meter
    review_status: Mapped[str] = mapped_column(String(30), default="pending", index=True)
    teacher_comment: Mapped[str] = mapped_column(Text, default="")
    qr_lookup_token: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 14. map_markers
class MapMarker(Base):
    __tablename__ = "map_markers"
    __table_args__ = (Index("ix_map_markers_lat_lng", "latitude", "longitude"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    school_id: Mapped[Optional[int]] = mapped_column(ForeignKey("schools.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    marker_type: Mapped[str] = mapped_column(String(40), index=True)
    # water_survey (blue) | verified_action (green) | needs_survey (yellow) | pollution_alert (red) | stem_project (purple) | trash_collection (teal) | unverified (gray)
    water_source_type: Mapped[str] = mapped_column(String(60), default="river")
    province: Mapped[str] = mapped_column(String(120), default="TP. Hồ Chí Minh", index=True)
    school_name: Mapped[str] = mapped_column(String(200), default="")
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    survey_date: Mapped[str] = mapped_column(String(30), default="")
    before_image_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    after_image_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    measured_ph: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    analysis_summary: Mapped[str] = mapped_column(Text, default="")
    environment_description: Mapped[str] = mapped_column(Text, default="")
    improvement_action: Mapped[str] = mapped_column(Text, default="")
    proposed_solution: Mapped[str] = mapped_column(Text, default="")
    review_status: Mapped[str] = mapped_column(String(30), default="pending", index=True)
    linked_activity_id: Mapped[Optional[int]] = mapped_column(ForeignKey("activities.id"), nullable=True)
    linked_sample_id: Mapped[Optional[int]] = mapped_column(ForeignKey("water_samples.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 15. community_posts
class CommunityPost(Base):
    __tablename__ = "community_posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    classroom_group: Mapped[str] = mapped_column(String(80), default="Cộng đồng chung", index=True)
    topic_tag: Mapped[str] = mapped_column(String(60), default="tiet-kiem-nuoc", index=True)
    post_type: Mapped[str] = mapped_column(String(40), default="story")  # story | stem_project | water_tip | initiative_vote
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    image_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    video_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    votes_count: Mapped[int] = mapped_column(Integer, default=0)
    reactions_count: Mapped[int] = mapped_column(Integer, default=0)
    comments_count: Mapped[int] = mapped_column(Integer, default=0)
    reported_count: Mapped[int] = mapped_column(Integer, default=0)
    moderation_status: Mapped[str] = mapped_column(String(30), default="visible", index=True)  # visible | hidden | needs_edit
    moderation_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 16. comments
class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    post_id: Mapped[Optional[int]] = mapped_column(ForeignKey("community_posts.id", ondelete="CASCADE"), index=True, nullable=True)
    activity_id: Mapped[Optional[int]] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), index=True, nullable=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_hidden: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 17. reactions
class Reaction(Base):
    __tablename__ = "reactions"
    __table_args__ = (UniqueConstraint("user_id", "target_type", "target_id", name="uq_user_reaction_target"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    target_type: Mapped[str] = mapped_column(String(30))  # post | activity | vote
    target_id: Mapped[int] = mapped_column(Integer, index=True)
    reaction_kind: Mapped[str] = mapped_column(String(20), default="like")  # like | love | eco | vote
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 18. challenges
class Challenge(Base):
    __tablename__ = "challenges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    title_vi: Mapped[str] = mapped_column(String(200))
    title_en: Mapped[str] = mapped_column(String(200))
    description_vi: Mapped[str] = mapped_column(Text)
    description_en: Mapped[str] = mapped_column(Text)
    total_days: Mapped[int] = mapped_column(Integer, default=21)
    min_days_for_certificate: Mapped[int] = mapped_column(Integer, default=21)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 19. challenge_days
class ChallengeDay(Base):
    __tablename__ = "challenge_days"
    __table_args__ = (UniqueConstraint("challenge_id", "day_number", name="uq_challenge_day_num"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    challenge_id: Mapped[int] = mapped_column(ForeignKey("challenges.id", ondelete="CASCADE"), index=True)
    day_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title_vi: Mapped[str] = mapped_column(String(220), nullable=False)
    title_en: Mapped[str] = mapped_column(String(220), nullable=False)
    guide_vi: Mapped[str] = mapped_column(Text, nullable=False)
    guide_en: Mapped[str] = mapped_column(Text, nullable=False)
    task_vi: Mapped[str] = mapped_column(Text, nullable=False)
    task_en: Mapped[str] = mapped_column(Text, nullable=False)
    reflection_question_vi: Mapped[str] = mapped_column(Text, nullable=False)
    reflection_question_en: Mapped[str] = mapped_column(Text, nullable=False)
    illustration_url: Mapped[str] = mapped_column(String(300), default="/images/hero_banner.jpg")
    reward_points: Mapped[int] = mapped_column(Integer, default=15)


# 20. challenge_submissions
class ChallengeSubmission(Base):
    __tablename__ = "challenge_submissions"
    __table_args__ = (UniqueConstraint("user_id", "challenge_day_id", name="uq_user_challenge_day"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    challenge_id: Mapped[int] = mapped_column(ForeignKey("challenges.id"), index=True)
    challenge_day_id: Mapped[int] = mapped_column(ForeignKey("challenge_days.id"), index=True)
    day_number: Mapped[int] = mapped_column(Integer, nullable=False)
    reflection_answer: Mapped[str] = mapped_column(Text, default="")
    evidence_note: Mapped[str] = mapped_column(Text, default="")
    evidence_image_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    water_saved_liters: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(30), default="completed")  # completed | verified
    points_awarded: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 21. water_transactions
class WaterTransaction(Base):
    __tablename__ = "water_transactions"
    __table_args__ = (UniqueConstraint("idempotency_key", name="uq_water_tx_idempotency"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    idempotency_key: Mapped[str] = mapped_column(String(100), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    classroom_id: Mapped[Optional[int]] = mapped_column(ForeignKey("classrooms.id"), index=True, nullable=True)
    school_id: Mapped[Optional[int]] = mapped_column(ForeignKey("schools.id"), index=True, nullable=True)
    source_type: Mapped[str] = mapped_column(String(40))  # activity | calculator_verified
    source_id: Mapped[int] = mapped_column(Integer)
    volume_category: Mapped[str] = mapped_column(String(40), index=True)
    # measured | estimated | rainwater | reused (NEVER green points!)
    liters: Mapped[float] = mapped_column(Float, nullable=False)
    formula_expression: Mapped[str] = mapped_column(String(220), default="")
    inputs_json: Mapped[str] = mapped_column(Text, default="{}")
    method_note: Mapped[str] = mapped_column(String(250), default="")
    is_verified: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    verified_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 22. green_points
class GreenPointLedger(Base):
    __tablename__ = "green_points"
    __table_args__ = (UniqueConstraint("idempotency_key", name="uq_green_pts_idempotency"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    idempotency_key: Mapped[str] = mapped_column(String(100), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    points: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(220), nullable=False)
    source_type: Mapped[str] = mapped_column(String(40))  # activity | challenge | stem_3d | water_scan | badge
    source_id: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 23. badges
class Badge(Base):
    __tablename__ = "badges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    name_vi: Mapped[str] = mapped_column(String(140), nullable=False)
    name_en: Mapped[str] = mapped_column(String(140), nullable=False)
    description_vi: Mapped[str] = mapped_column(Text, default="")
    description_en: Mapped[str] = mapped_column(Text, default="")
    icon_shape: Mapped[str] = mapped_column(String(50), default="droplet_gold")
    color_hex: Mapped[str] = mapped_column(String(12), default="#009FE3")
    criteria_type: Mapped[str] = mapped_column(String(50), default="points")  # points | activities | water_liters | challenge_days | stem_count | scan_count | manual
    criteria_threshold: Mapped[float] = mapped_column(Float, default=50.0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 24. user_badges
class UserBadge(Base):
    __tablename__ = "user_badges"
    __table_args__ = (UniqueConstraint("user_id", "badge_id", name="uq_user_badge"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    badge_id: Mapped[int] = mapped_column(ForeignKey("badges.id"), index=True)
    awarded_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 25. stem_models
class StemModel(Base):
    __tablename__ = "stem_models"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    order_index: Mapped[int] = mapped_column(Integer, default=1)
    title_vi: Mapped[str] = mapped_column(String(200), nullable=False)
    title_en: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(80), default="engineering")
    summary_vi: Mapped[str] = mapped_column(Text, default="")
    summary_en: Mapped[str] = mapped_column(Text, default="")
    scientific_note_vi: Mapped[str] = mapped_column(Text, default="")
    scientific_note_en: Mapped[str] = mapped_column(Text, default="")
    glb_url: Mapped[str] = mapped_column(String(300), nullable=False)
    thumbnail_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    youtube_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    pdf_guide_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    parts_json: Mapped[str] = mapped_column(Text, default="[]")
    parameters_json: Mapped[str] = mapped_column(Text, default="[]")
    practical_task_vi: Mapped[str] = mapped_column(Text, default="")
    practical_task_en: Mapped[str] = mapped_column(Text, default="")
    quiz_json: Mapped[str] = mapped_column(Text, default="[]")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 26. stem_experiments
class StemExperiment(Base):
    __tablename__ = "stem_experiments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    stem_model_id: Mapped[int] = mapped_column(ForeignKey("stem_models.id"), index=True)
    parameters_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    computed_outputs_json: Mapped[str] = mapped_column(Text, default="{}")
    duration_seconds: Mapped[int] = mapped_column(Integer, default=60)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 27. stem_results
class StemResult(Base):
    __tablename__ = "stem_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    stem_model_id: Mapped[int] = mapped_column(ForeignKey("stem_models.id"), index=True)
    quiz_score: Mapped[int] = mapped_column(Integer, default=0)
    quiz_total: Mapped[int] = mapped_column(Integer, default=3)
    task_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    interaction_seconds: Mapped[int] = mapped_column(Integer, default=0)
    points_awarded: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 28. certificates
class Certificate(Base):
    __tablename__ = "certificates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    verify_code: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    certificate_type: Mapped[str] = mapped_column(String(60), default="challenge_21_days")
    title_vi: Mapped[str] = mapped_column(String(220))
    title_en: Mapped[str] = mapped_column(String(220))
    recipient_display_name: Mapped[str] = mapped_column(String(150))  # Non-sensitive display name + school only
    school_display_name: Mapped[str] = mapped_column(String(200))
    issued_by_name: Mapped[str] = mapped_column(String(150), default="Hội đồng Giáo viên STEM")
    issued_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 29. notifications
class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title_vi: Mapped[str] = mapped_column(String(200))
    title_en: Mapped[str] = mapped_column(String(200))
    message_vi: Mapped[str] = mapped_column(Text)
    message_en: Mapped[str] = mapped_column(Text)
    link_path: Mapped[str] = mapped_column(String(180), default="/")
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 30. learning_resources
class LearningResource(Base):
    __tablename__ = "learning_resources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    topic: Mapped[str] = mapped_column(String(80), index=True)
    title_vi: Mapped[str] = mapped_column(String(220))
    title_en: Mapped[str] = mapped_column(String(220))
    content_vi: Mapped[str] = mapped_column(Text)
    content_en: Mapped[str] = mapped_column(Text)
    keywords: Mapped[str] = mapped_column(String(300), default="")
    is_teacher_verified: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 31. audit_logs
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), index=True, nullable=True)
    action: Mapped[str] = mapped_column(String(100), index=True)
    target_entity: Mapped[str] = mapped_column(String(80))
    target_id: Mapped[str] = mapped_column(String(60), default="")
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    ip_address: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


# 32. system_settings
class SystemSetting(Base):
    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    value_json: Mapped[str] = mapped_column(Text, default="{}")
    description: Mapped[str] = mapped_column(String(250), default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

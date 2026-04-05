from datetime import datetime

from sqlalchemy import String, Boolean, Text, DateTime, ForeignKey, Integer, CheckConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector

from app.database import Base
from app.config import get_settings

settings = get_settings()


class SrTicket(Base):
    __tablename__ = "sr_tickets"
    __table_args__ = (
        CheckConstraint(
            "category IN ('장애', '개선요청', '문의', '데이터처리', '권한요청')",
            name="chk_sr_category"
        ),
        CheckConstraint(
            "priority IN ('긴급', '높음', '보통', '낮음')",
            name="chk_sr_priority"
        ),
        CheckConstraint(
            "status IN ('접수', '처리중', '완료', '보류')",
            name="chk_sr_status"
        ),
        Index("idx_sr_composite_filter", "project_id", "status", "is_deleted"),
        Index("idx_sr_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(Integer, ForeignKey("projects.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    priority: Mapped[str] = mapped_column(String(20), nullable=False, default="보통")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="접수")
    created_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    assigned_to: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    embedding = mapped_column(Vector(settings.EMBEDDING_DIMENSION), nullable=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    project = relationship("Project", back_populates="sr_tickets")
    creator = relationship("User", foreign_keys=[created_by])
    assignee = relationship("User", foreign_keys=[assigned_to])
    resolutions = relationship("Resolution", back_populates="sr_ticket", cascade="all, delete-orphan")

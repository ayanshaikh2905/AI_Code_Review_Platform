from datetime import datetime, timezone
import uuid
from typing import Optional
from sqlalchemy import String, Float, DateTime, ForeignKey, Integer, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


class CodeMetrics(Base):
    __tablename__ = "code_metrics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    repository_id: Mapped[str] = mapped_column(String(36), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False, index=True)
    pull_request_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("pull_requests.id", ondelete="CASCADE"), nullable=True, index=True)
    
    file_path: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    language: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    lines_of_code: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    comment_lines: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    blank_lines: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    cyclomatic_complexity: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    maintainability_index: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)
    security_vulnerabilities_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicate_code_blocks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    ast_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    repository: Mapped["Repository"] = relationship("Repository", back_populates="metrics")

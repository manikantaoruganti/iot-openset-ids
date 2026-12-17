import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    DateTime,
    JSON,
    ForeignKey,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db.base import Base

class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    filename = Column(String, nullable=False)
    storage_path = Column(String, nullable=False) # Path relative to UPLOAD_FOLDER or absolute
    row_count = Column(Integer, nullable=False)
    column_count = Column(Integer, nullable=False)
    columns = Column(JSON, nullable=False) # Store as JSON array of strings
    missing_values_summary = Column(JSON, nullable=False) # Store as JSON array of dicts
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    analyses = relationship("Analysis", back_populates="dataset")

class Model(Base):
    __tablename__ = "models"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    version = Column(String, nullable=False)
    description = Column(String, nullable=True)
    task = Column(String, nullable=False) # e.g., "classification", "anomaly_detection"
    supported_input_format = Column(String, default="csv")
    availability = Column(String, nullable=False, default="not_configured") # e.g., "available", "loading_error", "not_configured"
    model_metadata = Column("metadata", JSON, nullable=True)
    trained_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (UniqueConstraint("name", "version", name="_name_version_uc"),)

    analyses = relationship("Analysis", back_populates="model")

class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    dataset_id = Column(String, ForeignKey("datasets.id"), nullable=False, index=True)
    model_id = Column(String, ForeignKey("models.id"), nullable=False, index=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)
    status = Column(String, default="completed", nullable=False, index=True) # "queued", "processing", "completed", "partially_completed", "failed"
    total_rows = Column(Integer, nullable=True)
    processed_rows = Column(Integer, nullable=False, default=0)
    failed_rows = Column(Integer, nullable=False, default=0)
    error_message = Column(String, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=True)
    prediction_summary = Column(JSON, nullable=False) # Store summary counts

    dataset = relationship("Dataset", back_populates="analyses")
    model = relationship("Model", back_populates="analyses")
    flow_predictions = relationship("FlowPrediction", back_populates="analysis", cascade="all, delete-orphan")

class FlowPrediction(Base):
    __tablename__ = "flow_predictions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    analysis_id = Column(String, ForeignKey("analyses.id", ondelete="CASCADE"), nullable=False, index=True)
    flow_index = Column(Integer, nullable=False)
    flow_id = Column(String, nullable=False)
    prediction = Column(String, nullable=False)
    category = Column(String, nullable=False) # "normal", "known_attack", "potential_unknown_attack"
    status = Column(String, nullable=False) # "Normal", "Known Attack", "Unseen / Rejected"
    confidence = Column(Float, nullable=False)
    reconstruction_error = Column(Float, nullable=True)
    rejection_reason = Column(String, nullable=True)
    protocol = Column(String, nullable=True, default="OTHER")
    duration = Column(Float, nullable=True, default=0.0)
    rate = Column(Float, nullable=True, default=0.0)
    features_summary = Column(JSON, nullable=True) # Selected flow metrics
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    analysis = relationship("Analysis", back_populates="flow_predictions")

    __table_args__ = (
        UniqueConstraint("analysis_id", "flow_index", name="uq_analysis_flow_index"),
        Index("idx_analysis_flow", "analysis_id", "flow_index"),
        Index("idx_analysis_category_flow", "analysis_id", "category", "flow_index"),
        Index("idx_analysis_prediction", "analysis_id", "prediction"),
        Index("idx_analysis_confidence", "analysis_id", "confidence"),
        Index("idx_analysis_protocol", "analysis_id", "protocol"),
    )

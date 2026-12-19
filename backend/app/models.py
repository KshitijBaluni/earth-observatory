"""Database tables.

Every record table carries provenance (source, external_id, licence, attribution, fetched_at, is_demo).
(source, external_id) is unique, so re-ingesting the same upstream record is idempotent.
An integer `pk` keeps insertion order stable; `id` is the public record id the UI uses.
"""

from datetime import UTC, date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class Region(Base):
    __tablename__ = "region"

    key: Mapped[str] = mapped_column(String(8), primary_key=True)
    country: Mapped[str] = mapped_column(String(80))
    name: Mapped[str] = mapped_column(String(80))
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    ecosystem: Mapped[str] = mapped_column(String(80))
    ecosystems: Mapped[list[str]] = mapped_column(JSON, default=list)


class Record:
    """Columns shared by every record table."""

    pk: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    region_key: Mapped[str | None] = mapped_column(ForeignKey("region.key"), index=True)
    country: Mapped[str | None] = mapped_column(String(80))
    region_name: Mapped[str | None] = mapped_column(String(80))
    ecosystem: Mapped[str | None] = mapped_column(String(80))
    lat: Mapped[float | None] = mapped_column(Float)
    lon: Mapped[float | None] = mapped_column(Float)
    # provenance
    source: Mapped[str] = mapped_column(String(40), index=True)
    external_id: Mapped[str] = mapped_column(String(128))
    licence: Mapped[str | None] = mapped_column(String(80))
    attribution: Mapped[str | None] = mapped_column(String(200))
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, index=True)


class Alert(Record, Base):
    __tablename__ = "alert"
    __table_args__ = (UniqueConstraint("source", "external_id"),)

    category: Mapped[str] = mapped_column(String(60))
    type: Mapped[str] = mapped_column(String(120))
    area_ha: Mapped[float | None] = mapped_column(Float)
    confidence: Mapped[float | None] = mapped_column(Float)
    detection_source: Mapped[str | None] = mapped_column(String(200))
    observed_on: Mapped[date | None] = mapped_column(Date, index=True)
    status: Mapped[str] = mapped_column(String(40))


class RestorationSite(Record, Base):
    __tablename__ = "restoration_site"
    __table_args__ = (UniqueConstraint("source", "external_id"),)

    name: Mapped[str] = mapped_column(String(120))
    area_ha: Mapped[float | None] = mapped_column(Float)
    started_on: Mapped[date | None] = mapped_column(Date)
    progress_pct: Mapped[int | None] = mapped_column(Integer)
    field_status: Mapped[str | None] = mapped_column(String(40))
    ndvi: Mapped[float | None] = mapped_column(Float)
    objective: Mapped[str | None] = mapped_column(Text)


class HumanActivity(Record, Base):
    __tablename__ = "human_activity"
    __table_args__ = (UniqueConstraint("source", "external_id"),)

    name: Mapped[str] = mapped_column(String(120))
    reference: Mapped[str | None] = mapped_column(String(80))
    alert_ids: Mapped[list[str]] = mapped_column(JSON, default=list)
    obligation: Mapped[str | None] = mapped_column(Text)
    open_questions: Mapped[str | None] = mapped_column(Text)


class Occurrence(Record, Base):
    __tablename__ = "occurrence"
    __table_args__ = (UniqueConstraint("source", "external_id"),)

    species: Mapped[str] = mapped_column(String(160), index=True)
    iucn_status: Mapped[str | None] = mapped_column(String(4))
    basis: Mapped[str | None] = mapped_column(String(60))
    observed_on: Mapped[date | None] = mapped_column(Date)
    invasive: Mapped[bool | None] = mapped_column(Boolean)  # None = not reported by the source
    # GBIF dataset the record belongs to (UUID); groups dataset credits on the attributions panel
    dataset_key: Mapped[str | None] = mapped_column(String(40), index=True)


class GbifDataset(Base):
    """A GBIF dataset's title, looked up once per dataset key so the attributions panel can name it.

    Metadata about a source, not a record: it has no demo flag and is never shown on its own. Only the title
    is kept; the dataset's citation text names its authors, so it is not stored (its GBIF.org page has it).
    """

    __tablename__ = "gbif_dataset"

    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    title: Mapped[str] = mapped_column(String(300))
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Evidence(Record, Base):
    __tablename__ = "evidence"
    __table_args__ = (UniqueConstraint("source", "external_id"),)

    category: Mapped[str] = mapped_column(String(60))
    linked_id: Mapped[str | None] = mapped_column(String(64), index=True)
    org: Mapped[str | None] = mapped_column(String(120))
    url: Mapped[str | None] = mapped_column(String(300))
    observed_on: Mapped[date | None] = mapped_column(Date)
    processed_on: Mapped[date | None] = mapped_column(Date)
    method: Mapped[str | None] = mapped_column(String(120))
    confidence: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(40))
    reviewer: Mapped[str | None] = mapped_column(String(80))
    notes: Mapped[str | None] = mapped_column(Text)
    version: Mapped[str | None] = mapped_column(String(40))


class DataSource(Base):
    """A provider shown on the Data sources view."""

    __tablename__ = "data_source"

    name: Mapped[str] = mapped_column(String(80), primary_key=True)
    url: Mapped[str] = mapped_column(String(300))
    provides: Mapped[str] = mapped_column(String(200))
    terms: Mapped[str] = mapped_column(String(300))
    state: Mapped[str] = mapped_column(String(40), default="Not connected")
    position: Mapped[int] = mapped_column(Integer, default=0)


class SourceRun(Base):
    """One ingest run of one source. Feeds the source status in the UI."""

    __tablename__ = "source_run"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[str] = mapped_column(String(40), index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    rows_added: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text)


class ImageryAsset(Base):
    """A cached image (thumbnail, NDVI render) for a record. Files live on disk, not in the DB.

    One row per (record, kind, period), e.g. ("FIRMS-...", "ndvi", "before").
    """

    __tablename__ = "imagery_asset"
    __table_args__ = (
        UniqueConstraint("record_id", "kind", "period", name="uq_imagery_asset_record_kind_period"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    record_id: Mapped[str] = mapped_column(String(64), index=True)
    provider: Mapped[str] = mapped_column(String(40))
    # truecolor | ndvi, and before | after the alert date
    kind: Mapped[str] = mapped_column(String(20), default="truecolor", server_default="truecolor")
    period: Mapped[str] = mapped_column(String(10), default="after", server_default="after")
    window_from: Mapped[date | None] = mapped_column(Date)  # search window for the least-cloudy scene
    window_to: Mapped[date | None] = mapped_column(Date)
    licence: Mapped[str | None] = mapped_column(String(80))
    attribution: Mapped[str | None] = mapped_column(String(200))
    scene_id: Mapped[str | None] = mapped_column(String(160))
    captured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cloud_pct: Mapped[float | None] = mapped_column(Float)
    file_path: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

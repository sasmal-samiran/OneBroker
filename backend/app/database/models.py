from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


property_amenities = Table(
    "property_amenities",
    Base.metadata,
    Column(
        "property_id",
        PG_UUID(as_uuid=True),
        ForeignKey("properties.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "amenity_id",
        PG_UUID(as_uuid=True),
        ForeignKey("amenities.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Profile(Base, TimestampMixin):
    __tablename__ = "profiles"
    __table_args__ = (
        CheckConstraint(
            "role IN ('customer', 'owner', 'admin')", name="ck_profiles_role"
        ),
        Index("ix_profiles_role", "role"),
    )

    # Matches Supabase auth.users.id (FK added in Alembic migration so auth schema stays unmanaged)
    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False, server_default="customer")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    is_verified_owner: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )

    properties: Mapped[list["Property"]] = relationship(
        back_populates="owner", foreign_keys="Property.owner_id"
    )
    favourites: Mapped[list["Favourite"]] = relationship(
        back_populates="customer", cascade="all, delete-orphan"
    )
    owner_documents: Mapped[list["OwnerDocument"]] = relationship(
        back_populates="owner",
        foreign_keys="OwnerDocument.owner_id",
        cascade="all, delete-orphan",
    )


class Location(Base, TimestampMixin):
    __tablename__ = "locations"
    __table_args__ = (
        UniqueConstraint("city", "locality", name="uq_locations_city_locality"),
        Index("ix_locations_city_active", "city", "is_active"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    locality: Mapped[str] = mapped_column(String(120), nullable=False)
    state: Mapped[str] = mapped_column(String(100), nullable=False, server_default="West Bengal")
    country: Mapped[str] = mapped_column(String(80), nullable=False, server_default="India")
    landmark: Mapped[str | None] = mapped_column(String(180), nullable=True)
    slug: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    is_popular: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")


class Amenity(Base):
    __tablename__ = "amenities"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Property(Base, TimestampMixin):
    __tablename__ = "properties"
    __table_args__ = (
        CheckConstraint(
            "category IN ('boys_pg', 'girls_pg', 'coliving_pg', 'shared_room', 'single_room', 'flat')",
            name="ck_properties_category",
        ),
        CheckConstraint(
            "gender_preference IN ('male', 'female', 'any')",
            name="ck_properties_gender_preference",
        ),
        CheckConstraint(
            "room_type IN ('private', 'double_sharing', 'triple_sharing', 'dormitory', 'studio', '1bhk', '2bhk', '3bhk', 'other')",
            name="ck_properties_room_type",
        ),
        CheckConstraint(
            "food_availability IN ('included', 'optional', 'not_available')",
            name="ck_properties_food_availability",
        ),
        CheckConstraint(
            "verification_status IN ('pending', 'approved', 'rejected', 'archived')",
            name="ck_properties_verification_status",
        ),
        CheckConstraint("monthly_rent > 0", name="ck_properties_positive_rent"),
        CheckConstraint("security_deposit >= 0", name="ck_properties_nonneg_deposit"),
        CheckConstraint("available_beds >= 0", name="ck_properties_nonneg_beds"),
        Index("ix_properties_search_status_city_loc", "verification_status", "is_available", "city", "locality"),
        Index("ix_properties_category_rent", "category", "monthly_rent"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    location_id: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("locations.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    name: Mapped[str] = mapped_column(String(180), nullable=False)
    slug: Mapped[str] = mapped_column(String(220), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    address: Mapped[str] = mapped_column(String(300), nullable=False)
    locality: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(100), nullable=False, server_default="West Bengal")
    pincode: Mapped[str | None] = mapped_column(String(12), nullable=True)
    landmark: Mapped[str | None] = mapped_column(String(180), nullable=True)

    monthly_rent: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, index=True)
    security_deposit: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, server_default="0"
    )
    room_type: Mapped[str] = mapped_column(String(30), nullable=False)
    gender_preference: Mapped[str] = mapped_column(String(16), nullable=False)
    food_availability: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="not_available"
    )
    rules: Mapped[str | None] = mapped_column(Text, nullable=True)

    available_beds: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    is_featured: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    verification_status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="pending", index=True
    )
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    owner: Mapped["Profile"] = relationship(back_populates="properties", foreign_keys=[owner_id])
    location: Mapped["Location | None"] = relationship()
    images: Mapped[list["PropertyImage"]] = relationship(
        back_populates="property",
        cascade="all, delete-orphan",
        order_by="PropertyImage.sort_order",
    )
    amenities: Mapped[list["Amenity"]] = relationship(secondary=property_amenities)
    enquiries: Mapped[list["Enquiry"]] = relationship(
        back_populates="property", cascade="all, delete-orphan"
    )


class PropertyImage(Base):
    __tablename__ = "property_images"
    __table_args__ = (
        Index("ix_property_images_property_sort", "property_id", "sort_order"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    property_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("properties.id", ondelete="CASCADE"),
        nullable=False,
    )
    object_key: Mapped[str] = mapped_column(String(300), unique=True, nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    alt_text: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    property: Mapped["Property"] = relationship(back_populates="images")


class Favourite(Base):
    __tablename__ = "favourites"
    __table_args__ = (
        UniqueConstraint("customer_id", "property_id", name="uq_favourites_customer_property"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    customer_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    property_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("properties.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    customer: Mapped["Profile"] = relationship(back_populates="favourites")
    property: Mapped["Property"] = relationship()


class Enquiry(Base, TimestampMixin):
    __tablename__ = "enquiries"
    __table_args__ = (
        CheckConstraint(
            "status IN ('new', 'contacted', 'scheduled', 'closed')",
            name="ck_enquiries_status",
        ),
        Index("ix_enquiries_owner_status", "owner_id", "status"),
        Index("ix_enquiries_customer_created", "customer_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    customer_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    property_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("properties.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    owner_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    message: Mapped[str] = mapped_column(Text, nullable=False)
    contact_name: Mapped[str] = mapped_column(String(150), nullable=False)
    contact_phone: Mapped[str] = mapped_column(String(20), nullable=False)
    contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)

    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="new")
    owner_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    property: Mapped["Property"] = relationship(back_populates="enquiries")


class OwnerDocument(Base, TimestampMixin):
    __tablename__ = "owner_documents"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'verified', 'rejected')",
            name="ck_owner_documents_status",
        ),
        Index("ix_owner_documents_owner_status", "owner_id", "status"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    document_type: Mapped[str] = mapped_column(String(60), nullable=False)
    object_key: Mapped[str] = mapped_column(String(300), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="pending")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[UUID | None] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("profiles.id", ondelete="SET NULL"),
        nullable=True,
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    owner: Mapped["Profile"] = relationship(
        back_populates="owner_documents", foreign_keys=[owner_id]
    )

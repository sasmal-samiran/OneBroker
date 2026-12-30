from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

PropertyCategory = Literal[
    "boys_pg", "girls_pg", "coliving_pg", "shared_room", "single_room", "flat"
]
GenderPreference = Literal["male", "female", "any"]
RoomType = Literal[
    "private",
    "double_sharing",
    "triple_sharing",
    "dormitory",
    "studio",
    "1bhk",
    "2bhk",
    "3bhk",
    "other",
]
FoodAvailability = Literal["included", "optional", "not_available"]
VerificationStatus = Literal["pending", "approved", "rejected", "archived"]


class LocationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    city: str
    locality: str
    state: str
    country: str
    landmark: str | None
    slug: str
    is_popular: bool


class AmenityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str


class PropertyImageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    url: str
    alt_text: str | None
    is_primary: bool
    sort_order: int


class PropertySummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    slug: str
    category: str
    locality: str
    city: str
    state: str
    landmark: str | None
    monthly_rent: Decimal
    security_deposit: Decimal
    room_type: str
    gender_preference: str
    food_availability: str
    available_beds: int
    is_available: bool
    is_featured: bool
    verification_status: str
    primary_image_url: str | None = None
    amenities: list[AmenityResponse] = Field(default_factory=list)
    created_at: datetime


class PropertyDetailResponse(PropertySummaryResponse):
    owner_id: UUID
    location_id: UUID | None
    description: str | None
    address: str
    pincode: str | None
    rules: str | None
    rejection_reason: str | None = None
    images: list[PropertyImageResponse] = Field(default_factory=list)
    owner_name: str | None = None
    owner_verified: bool = False
    updated_at: datetime


class PaginatedPropertiesResponse(BaseModel):
    items: list[PropertySummaryResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class PropertyCreateRequest(BaseModel):
    name: str = Field(min_length=3, max_length=180)
    category: PropertyCategory
    description: str | None = Field(default=None, max_length=4000)
    address: str = Field(min_length=5, max_length=300)
    locality: str = Field(min_length=2, max_length=120)
    city: str = Field(default="Barasat", min_length=2, max_length=100)
    state: str = Field(default="West Bengal", min_length=2, max_length=100)
    pincode: str | None = Field(default=None, max_length=12)
    landmark: str | None = Field(default=None, max_length=180)
    location_id: UUID | None = None
    monthly_rent: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    security_deposit: Decimal = Field(default=Decimal("0"), ge=0, max_digits=10, decimal_places=2)
    room_type: RoomType
    gender_preference: GenderPreference
    food_availability: FoodAvailability = "not_available"
    rules: str | None = Field(default=None, max_length=3000)
    available_beds: int = Field(default=1, ge=0, le=500)
    amenity_slugs: list[str] = Field(default_factory=list, max_length=30)


class PropertyUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=180)
    category: PropertyCategory | None = None
    description: str | None = Field(default=None, max_length=4000)
    address: str | None = Field(default=None, min_length=5, max_length=300)
    locality: str | None = Field(default=None, min_length=2, max_length=120)
    city: str | None = Field(default=None, min_length=2, max_length=100)
    state: str | None = Field(default=None, min_length=2, max_length=100)
    pincode: str | None = Field(default=None, max_length=12)
    landmark: str | None = Field(default=None, max_length=180)
    location_id: UUID | None = None
    monthly_rent: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    security_deposit: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    room_type: RoomType | None = None
    gender_preference: GenderPreference | None = None
    food_availability: FoodAvailability | None = None
    rules: str | None = Field(default=None, max_length=3000)
    available_beds: int | None = Field(default=None, ge=0, le=500)
    amenity_slugs: list[str] | None = Field(default=None, max_length=30)


class PropertyAvailabilityUpdateRequest(BaseModel):
    monthly_rent: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    security_deposit: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    available_beds: int | None = Field(default=None, ge=0, le=500)
    is_available: bool | None = None

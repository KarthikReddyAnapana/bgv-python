# Imports date, datetime from datetime.
from datetime import date, datetime
# Imports Enum from enum.
from enum import Enum
from typing import Optional
# Imports uuid4 from uuid.
from uuid import uuid4

# Imports BaseModel, ConfigDict, field_validator from pydantic.
from pydantic import BaseModel, ConfigDict, field_validator
# Imports Field from pydantic.
from pydantic import Field as PField
from pydantic.alias_generators import to_camel
# Imports Field, SQLModel from sqlmodel.
from sqlmodel import Field, SQLModel


# --- Enums (values mirror the Java enums exactly) ---
class UserRole(str, Enum):
    # Stores 'PM' in PM.
    PM = "PM"
    # Stores 'PMO_ADMIN' in PMO_ADMIN.
    PMO_ADMIN = "PMO_ADMIN"
    # Stores 'SUPER_ADMIN' in SUPER_ADMIN.
    SUPER_ADMIN = "SUPER_ADMIN"
    # Legacy values are retained for existing database rows during upgrades.
    # Stores 'SYSTEM_ADMIN' in SYSTEM_ADMIN.
    SYSTEM_ADMIN = "SYSTEM_ADMIN"
    # Stores 'CLIENT_USER' in CLIENT_USER.
    CLIENT_USER = "CLIENT_USER"
    # Stores 'VERIFICATION_AGENT' in VERIFICATION_AGENT.
    VERIFICATION_AGENT = "VERIFICATION_AGENT"
    # Stores 'CANDIDATE' in CANDIDATE.
    CANDIDATE = "CANDIDATE"


class EmployeeType(str, Enum):
    # Stores 'LTIM_ASSOCIATES' in LTIM_ASSOCIATES.
    LTIM_ASSOCIATES = "LTIM_ASSOCIATES"
    # Stores 'YET_TO_JOIN' in YET_TO_JOIN.
    YET_TO_JOIN = "YET_TO_JOIN"


class ResourceType(str, Enum):
    # Stores 'EXTERNAL' in EXTERNAL.
    EXTERNAL = "EXTERNAL"
    # Stores 'INTERNAL' in INTERNAL.
    INTERNAL = "INTERNAL"


class GeoRegion(str, Enum):
    # Stores 'INDIA' in INDIA.
    INDIA = "INDIA"
    # Stores 'LATAM' in LATAM.
    LATAM = "LATAM"
    # Stores 'EUROPE' in EUROPE.
    EUROPE = "EUROPE"
    # Stores 'APAC' in APAC.
    APAC = "APAC"
    # Stores 'AUSTRALIA' in AUSTRALIA.
    AUSTRALIA = "AUSTRALIA"
    # Stores 'USA_AND_CANADA' in USA_AND_CANADA.
    USA_AND_CANADA = "USA_AND_CANADA"


class Country(str, Enum):
    INDIA = "INDIA"
    # Stores 'USA' in USA.
    USA = "USA"
    # Stores 'CANADA' in CANADA.
    CANADA = "CANADA"
    # Stores 'UK' in UK.
    UK = "UK"
    AUSTRALIA = "AUSTRALIA"
    # Stores 'MEXICO' in MEXICO.
    MEXICO = "MEXICO"
    # Stores 'BRAZIL' in BRAZIL.
    BRAZIL = "BRAZIL"
    # Stores 'GERMANY' in GERMANY.
    GERMANY = "GERMANY"
    # Stores 'FRANCE' in FRANCE.
    FRANCE = "FRANCE"
    # Stores 'POLAND' in POLAND.
    POLAND = "POLAND"
    # Stores 'NETHERLANDS' in NETHERLANDS.
    NETHERLANDS = "NETHERLANDS"
    # Stores 'UNITED_KINGDOM' in UNITED_KINGDOM.
    UNITED_KINGDOM = "UNITED_KINGDOM"
    # Stores 'COSTA_RICA' in COSTA_RICA.
    COSTA_RICA = "COSTA_RICA"
    # Stores 'COLOMBIA' in COLOMBIA.
    COLOMBIA = "COLOMBIA"
    # Stores 'BOLIVIA' in BOLIVIA.
    BOLIVIA = "BOLIVIA"
    # Stores 'ARGENTINA' in ARGENTINA.
    ARGENTINA = "ARGENTINA"
    # Stores 'ECUADOR' in ECUADOR.
    ECUADOR = "ECUADOR"
    # Stores 'UAE' in UAE.
    UAE = "UAE"
    # Stores 'MALAYSIA' in MALAYSIA.
    MALAYSIA = "MALAYSIA"
    # Stores 'JAPAN' in JAPAN.
    JAPAN = "JAPAN"
    # Stores 'SINGAPORE' in SINGAPORE.
    SINGAPORE = "SINGAPORE"


class RequestStatus(str, Enum):
    # Stores 'PENDING' in PENDING.
    PENDING = "PENDING"
    # Stores 'APPROVED' in APPROVED.
    APPROVED = "APPROVED"
    # Stores 'REJECTED' in REJECTED.
    REJECTED = "REJECTED"
    # Stores 'ON_HOLD' in ON_HOLD.
    ON_HOLD = "ON_HOLD"


class OnboardingType(str, Enum):
    # Stores 'REGULAR_REQUEST' in REGULAR_REQUEST.
    REGULAR_REQUEST = "REGULAR_REQUEST"
    # Stores 'EXPRESS_REQUEST' in EXPRESS_REQUEST.
    EXPRESS_REQUEST = "EXPRESS_REQUEST"


class BgvUserRole(str, Enum):
    PM = "PM"
    # Stores 'ADMIN' in ADMIN.
    ADMIN = "ADMIN"


class Priority(str, Enum):
    # Stores 'HIGH' in HIGH.
    HIGH = "HIGH"
    # Stores 'NORMAL' in NORMAL.
    NORMAL = "NORMAL"
    # Stores 'LOW' in LOW.
    LOW = "LOW"


# Defines the uuid function; arguments: none.
def _uuid() -> str:
    # Returns str(uuid4()) to the caller.
    return str(uuid4())


class CamelModel(SQLModel):
    # Keep Python/database names in snake_case while exposing camelCase API fields.
    # Stores ConfigDict(alias_generator=to_camel, populate_by_name=True) in model_config.
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


# --- Persistence models ---
class Organization(CamelModel, table=True):
    # Stores 'organizations' in __tablename__.
    __tablename__ = "organizations"

    # Sets typed value Field(default_factory=_uuid, primary_key=True, max_length=36) on id.
    id: Optional[str] = Field(default_factory=_uuid, primary_key=True, max_length=36)
    # Declares the typed value name.
    name: str
    # Sets typed value None on created_at.
    created_at: Optional[datetime] = None
    # Sets typed value None on updated_at.
    updated_at: Optional[datetime] = None


class User(CamelModel, table=True):
    # Stores 'users' in __tablename__.
    __tablename__ = "users"

    id: Optional[str] = Field(default_factory=_uuid, primary_key=True, max_length=36)
    # Sets typed value Field(unique=True, index=True) on email.
    email: str = Field(unique=True, index=True)
    # Declares the typed value password_hash.
    password_hash: str
    # Sets typed value Field(max_length=100) on first_name.
    first_name: str = Field(max_length=100)
    # Sets typed value Field(max_length=100) on last_name.
    last_name: str = Field(max_length=100)
    # Sets typed value Field(max_length=50) on role.
    role: str = Field(max_length=50)
    # Sets typed value Field(default=None, max_length=36) on organization_id.
    organization_id: Optional[str] = Field(default=None, max_length=36)
    # Sets typed value Field(default=None, max_length=36) on candidate_id.
    candidate_id: Optional[str] = Field(default=None, max_length=36)
    # Sets typed value Field(default=None, max_length=50, unique=True) on ps_number.
    ps_number: Optional[str] = Field(default=None, max_length=50, unique=True)
    # Sets typed value True on enabled.
    enabled: bool = True
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @property
    # Defines the full name function; arguments: self.
    def full_name(self) -> str:
        # Returns f'{self.first_name} {self.last_name}' to the caller.
        return f"{self.first_name} {self.last_name}"


class BgvRequest(CamelModel, table=True):
    # Stores 'bgv_requests' in __tablename__.
    __tablename__ = "bgv_requests"

    id: Optional[str] = Field(default_factory=_uuid, primary_key=True, max_length=36)
    # Sets typed value Field(default=None, foreign_key='organizations.id', index=True, max_length=36) on organization_id.
    organization_id: Optional[str] = Field(default=None, foreign_key="organizations.id", index=True, max_length=36)
    # Sets typed value Field(default=None, foreign_key='users.id', max_length=36) on created_by_user_id.
    created_by_user_id: Optional[str] = Field(default=None, foreign_key="users.id", max_length=36)
    # Sets typed value Field(default=None, max_length=50) on ps_number.
    ps_number: Optional[str] = Field(default=None, max_length=50)
    # Sets typed value None on requested_by_name.
    requested_by_name: Optional[str] = None
    # Sets typed value None on rr_number.
    rr_number: Optional[float] = None
    # Sets typed value Field(default=None, max_length=50) on employee_type.
    employee_type: Optional[str] = Field(default=None, max_length=50)
    # Sets typed value Field(default=None, max_length=100, unique=True) on candidate_id.
    candidate_id: Optional[str] = Field(default=None, max_length=100, unique=True)
    # Sets typed value None on resource_name.
    resource_name: Optional[str] = None
    # Sets typed value Field(default=None, max_length=50, unique=True) on resource_ps_no.
    resource_ps_no: Optional[str] = Field(default=None, max_length=50, unique=True)
    # Sets typed value Field(default=None, max_length=50) on resource_type.
    resource_type: Optional[str] = Field(default=None, max_length=50)
    # Sets typed value Field(default=None, max_length=50) on geo_region.
    geo_region: Optional[str] = Field(default=None, max_length=50)
    # Sets typed value Field(default=None, max_length=50) on country.
    country: Optional[str] = Field(default=None, max_length=50)
    # Sets typed value Field(default=None, max_length=50) on status.
    status: Optional[str] = Field(default=None, max_length=50)
    # Sets typed value None on bgv_initiated_by.
    bgv_initiated_by: Optional[str] = None
    # Sets typed value Field(default=None, max_length=10000) on comments_from_pmo.
    comments_from_pmo: Optional[str] = Field(default=None, max_length=10000)
    # Sets typed value Field(default=None, max_length=10000) on bgv_stopped_reason.
    bgv_stopped_reason: Optional[str] = Field(default=None, max_length=10000)
    # Sets typed value Field(default=None, max_length=50) on onboarding_type.
    onboarding_type: Optional[str] = Field(default=None, max_length=50)
    # Sets typed value Field(default=None, max_length=20) on priority.
    priority: Optional[str] = Field(default=None, max_length=20)
    # Sets typed value Field(default=None, max_length=10) on interim_date.
    interim_date: Optional[str] = Field(default=None, max_length=10)
    # Sets typed value Field(default=None, max_length=100) on interim_status.
    interim_status: Optional[str] = Field(default=None, max_length=100)
    # Sets typed value Field(default=None, max_length=10) on final_bgv_date.
    final_bgv_date: Optional[str] = Field(default=None, max_length=10)
    # Sets typed value Field(default=None, max_length=100) on final_bgv_status.
    final_bgv_status: Optional[str] = Field(default=None, max_length=100)
    # Sets typed value Field(default=None, max_length=10) on request_submitted_on.
    request_submitted_on: Optional[str] = Field(default=None, max_length=10)
    created_at: Optional[int] = None
    updated_at: Optional[int] = None
    # Sets typed value Field(default=None, max_length=20) on user_role.
    user_role: Optional[str] = Field(default=None, max_length=20)


class BgvRequestHistory(CamelModel, table=True):
    # Stores 'bgv_request_history' in __tablename__.
    __tablename__ = "bgv_request_history"

    # Sets typed value Field(default_factory=_uuid, primary_key=True, max_length=36) on history_id.
    history_id: Optional[str] = Field(default_factory=_uuid, primary_key=True, max_length=36)
    # Sets typed value Field(default=None, max_length=36) on bgv_request_id.
    bgv_request_id: Optional[str] = Field(default=None, max_length=36)
    organization_id: Optional[str] = Field(default=None, max_length=36)
    # Sets typed value Field(default=None, max_length=36) on actor_user_id.
    actor_user_id: Optional[str] = Field(default=None, max_length=36)
    # Sets typed value Field(default=None, max_length=50) on action.
    action: Optional[str] = Field(default=None, max_length=50)
    ps_number: Optional[str] = Field(default=None, max_length=50)
    requested_by_name: Optional[str] = None
    rr_number: Optional[float] = None
    employee_type: Optional[str] = Field(default=None, max_length=50)
    # Sets typed value Field(default=None, max_length=100) on candidate_id.
    candidate_id: Optional[str] = Field(default=None, max_length=100)
    resource_name: Optional[str] = None
    # Sets typed value Field(default=None, max_length=50) on resource_ps_no.
    resource_ps_no: Optional[str] = Field(default=None, max_length=50)
    resource_type: Optional[str] = Field(default=None, max_length=50)
    geo_region: Optional[str] = Field(default=None, max_length=50)
    country: Optional[str] = Field(default=None, max_length=50)
    status: Optional[str] = Field(default=None, max_length=50)
    bgv_initiated_by: Optional[str] = None
    comments_from_pmo: Optional[str] = Field(default=None, max_length=10000)
    bgv_stopped_reason: Optional[str] = Field(default=None, max_length=10000)
    onboarding_type: Optional[str] = Field(default=None, max_length=50)
    priority: Optional[str] = Field(default=None, max_length=20)
    request_submitted_on: Optional[str] = Field(default=None, max_length=10)
    interim_date: Optional[str] = Field(default=None, max_length=10)
    interim_status: Optional[str] = Field(default=None, max_length=100)
    final_bgv_date: Optional[str] = Field(default=None, max_length=10)
    final_bgv_status: Optional[str] = Field(default=None, max_length=100)
    user_role: Optional[str] = Field(default=None, max_length=20)
    created_at: Optional[int] = None
    # Sets typed value None on snapshot_at.
    snapshot_at: Optional[int] = None


# --- API input models ---
class LoginRequest(BaseModel):
    # Sets typed value PField(pattern='^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$') on email.
    email: str = PField(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    # Declares the typed value password.
    password: str


class UserCreate(CamelModel):
    email: str = PField(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    # Sets typed value PField(min_length=12, max_length=128) on password.
    password: str = PField(min_length=12, max_length=128)
    # Sets typed value PField(min_length=1, max_length=100) on first_name.
    first_name: str = PField(min_length=1, max_length=100)
    # Sets typed value PField(min_length=1, max_length=100) on last_name.
    last_name: str = PField(min_length=1, max_length=100)
    # Declares the typed value role.
    role: UserRole
    # Sets typed value PField(default=None, pattern='^[0-9]+$', max_length=50) on ps_number.
    ps_number: Optional[str] = PField(default=None, pattern=r"^[0-9]+$", max_length=50)

    @field_validator("first_name", "last_name")
    @classmethod
    # Defines the normalize names function; arguments: cls, value.
    def _normalize_names(cls, value: str) -> str:
        # Stores value.strip() in normalized.
        normalized = value.strip()
        # Checks the condition not normalized.
        if not normalized:
            # Raises ValueError('Name must not be blank').
            raise ValueError("Name must not be blank")
        return normalized

    @field_validator("email")
    @classmethod
    # Defines the normalize email function; arguments: cls, value.
    def _normalize_email(cls, value: str) -> str:
        # Returns value.strip().lower() to the caller.
        return value.strip().lower()

    @field_validator("password")
    @classmethod
    # Defines the reject blank password function; arguments: cls, value.
    def _reject_blank_password(cls, value: str) -> str:
        # Checks the condition not value.strip().
        if not value.strip():
            # Raises ValueError('Password must not be blank').
            raise ValueError("Password must not be blank")
        # Returns value to the caller.
        return value


class BulkStatusUpdate(CamelModel):
    # Sets typed value PField(min_length=1, max_length=200) on request_ids.
    request_ids: list[str] = PField(min_length=1, max_length=200)
    # Declares the typed value status.
    status: RequestStatus
    # Sets typed value PField(min_length=1, max_length=10000) on comment.
    comment: str = PField(min_length=1, max_length=10000)
    # Sets typed value PField(default=None, max_length=10000) on stopped_reason.
    stopped_reason: Optional[str] = PField(default=None, max_length=10000)

    @field_validator("comment")
    @classmethod
    # Defines the normalize comment function; arguments: cls, value.
    def _normalize_comment(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            # Raises ValueError('Comment must not be blank').
            raise ValueError("Comment must not be blank")
        return normalized


class BgvRequestIn(BaseModel):
    # Validate incoming JSON separately from database rows; store enum values as strings.
    # Stores ConfigDict(alias_generator=to_camel, populate_by_name=True, str_strip_whitespace=True, use_enum_values=True) in model_config.
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        str_strip_whitespace=True,
        use_enum_values=True,
    )

    # Sets typed value PField(pattern='^[0-9]+$') on ps_number.
    ps_number: str = PField(pattern=r"^[0-9]+$")
    # Sets typed value PField(min_length=1) on requested_by_name.
    requested_by_name: str = PField(min_length=1)
    # Sets typed value PField(ge=0) on rr_number.
    rr_number: float = PField(ge=0)
    # Declares the typed value employee_type.
    employee_type: EmployeeType
    # Sets typed value None on candidate_id.
    candidate_id: Optional[str] = None
    # Sets typed value PField(min_length=1) on resource_name.
    resource_name: str = PField(min_length=1)
    # Sets typed value None on resource_ps_no.
    resource_ps_no: Optional[str] = None
    # Declares the typed value resource_type.
    resource_type: ResourceType
    # Declares the typed value geo_region.
    geo_region: GeoRegion
    # Declares the typed value country.
    country: Country
    status: RequestStatus
    # Sets typed value PField(min_length=1) on bgv_initiated_by.
    bgv_initiated_by: str = PField(min_length=1)
    # Sets typed value None on comments_from_pmo.
    comments_from_pmo: Optional[str] = None
    # Sets typed value None on bgv_stopped_reason.
    bgv_stopped_reason: Optional[str] = None
    # Declares the typed value onboarding_type.
    onboarding_type: OnboardingType
    # Sets typed value None on priority.
    priority: Optional[Priority] = None
    # Sets typed value None on interim_date.
    interim_date: Optional[str] = None
    # Sets typed value None on interim_status.
    interim_status: Optional[str] = None
    # Sets typed value None on final_bgv_date.
    final_bgv_date: Optional[str] = None
    # Sets typed value None on final_bgv_status.
    final_bgv_status: Optional[str] = None
    # Declares the typed value request_submitted_on.
    request_submitted_on: date
    # Declares the typed value user_role.
    user_role: BgvUserRole

    @field_validator("request_submitted_on")
    @classmethod
    # Defines the not future function; arguments: cls, value.
    def _not_future(cls, value: date) -> date:
        # Checks the condition value > date.today().
        if value > date.today():
            # Raises ValueError('Request submitted date cannot be in future').
            raise ValueError("Request submitted date cannot be in future")
        return value

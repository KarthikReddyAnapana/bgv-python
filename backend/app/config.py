# Imports field_validator, model_validator from pydantic.
from pydantic import Field, field_validator, model_validator
# Imports BaseSettings, SettingsConfigDict from pydantic_settings.
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Environment variables override these defaults; .env is resolved from the working directory.
    # Stores SettingsConfigDict(env_file='.env', extra='ignore') in model_config.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Sets typed value 'ChangeThisSecretKeyForPortfolioDevelopmentOnlyMustBe256BitsLong!!' on jwt_secret.
    jwt_secret: str = "ChangeThisSecretKeyForPortfolioDevelopmentOnlyMustBe256BitsLong!!"
    # Sets typed value 86400000 on jwt_expiration_ms.
    jwt_expiration_ms: int = 86_400_000
    # Sets typed value 'development' on app_env.
    app_env: str = "development"
    # Sets typed value 'http://localhost:5173,http://localhost:5174,http://localhost:5175' on cors_origins.
    cors_origins: str = "http://localhost:5173,http://localhost:5174,http://localhost:5175"
    # Sets typed value 'sqlite:///./data/bgverificationdb.sqlite' on database_url.
    database_url: str = "sqlite:///./data/bgverificationdb.sqlite"
    redis_url: str | None = None
    login_rate_limit: int = Field(default=10, gt=0)
    login_rate_window_seconds: int = Field(default=900, gt=0)
    # Sets typed value None on bootstrap_admin_email.
    bootstrap_admin_email: str | None = None
    # Sets typed value None on bootstrap_admin_password.
    bootstrap_admin_password: str | None = None
    # Sets typed value 'USA:USA_AND_CANADA,CANADA:USA_AND_CANADA,MEXICO:USA_AND_CANADA,INDIA:APAC,POLAND:EUROPE,NETHERLANDS:EUROPE,UNITED_KINGD on country_georegion_mapping.
    country_georegion_mapping: str = (
        "USA:USA_AND_CANADA,CANADA:USA_AND_CANADA,MEXICO:USA_AND_CANADA,INDIA:APAC,"
        "POLAND:EUROPE,NETHERLANDS:EUROPE,UNITED_KINGDOM:EUROPE,COSTA_RICA:LATAM,"
        "BRAZIL:LATAM,COLOMBIA:LATAM,BOLIVIA:LATAM,ARGENTINA:LATAM,ECUADOR:LATAM,"
        "UAE:APAC,MALAYSIA:APAC,JAPAN:APAC,SINGAPORE:APAC,AUSTRALIA:APAC"
    )

    @field_validator("app_env")
    @classmethod
    # Defines the normalize app env function; arguments: cls, value.
    def normalize_app_env(cls, value: str) -> str:
        # Stores value.strip().lower() in normalized.
        normalized = value.strip().lower()
        # Stores {'dev': 'development', 'prod': 'production'}.get(normalized, normalized) in normalized.
        normalized = {"dev": "development", "prod": "production"}.get(normalized, normalized)
        # Checks the condition normalized not in {'development', 'test', 'staging', 'production'}.
        if normalized not in {"development", "test", "staging", "production"}:
            # Raises ValueError('APP_ENV must be development, test, staging, or production').
            raise ValueError("APP_ENV must be development, test, staging, or production")
        # Returns normalized to the caller.
        return normalized

    @property
    # Defines the is production function; arguments: self.
    def is_production(self) -> bool:
        # Returns self.app_env in {'staging', 'production'} to the caller.
        return self.app_env in {"staging", "production"}

    @model_validator(mode="after")
    # Defines the validate production settings function; arguments: self.
    def validate_production_settings(self):
        # Checks the condition self.is_production.
        if self.is_production:
            # Checks the condition self.jwt_secret == 'ChangeThisSecretKeyForPortfolioDevelopmentOnlyMustBe256BitsLong!!'.
            if self.jwt_secret == "ChangeThisSecretKeyForPortfolioDevelopmentOnlyMustBe256BitsLong!!":
                # Raises ValueError('JWT_SECRET must be set to a unique secret in production').
                raise ValueError("JWT_SECRET must be set to a unique secret in production")
            # Checks the condition len(self.jwt_secret) < 32.
            if len(self.jwt_secret) < 32:
                # Raises ValueError('JWT_SECRET must contain at least 32 characters').
                raise ValueError("JWT_SECRET must contain at least 32 characters")
            # Checks the condition self.database_url.startswith('sqlite').
            if self.database_url.startswith("sqlite"):
                # Raises ValueError('Production deployments must use a persistent PostgreSQL database').
                raise ValueError("Production deployments must use a persistent PostgreSQL database")
            # Checks the condition bool(self.bootstrap_admin_email) != bool(self.bootstrap_admin_password).
            if bool(self.bootstrap_admin_email) != bool(self.bootstrap_admin_password):
                # Raises ValueError('Set both bootstrap administrator credentials or neither').
                raise ValueError("Set both bootstrap administrator credentials or neither")
            # Checks the condition self.bootstrap_admin_password and (not 12 <= len(self.bootstrap_admin_password.encode('utf-8')) <= 72).
            if self.bootstrap_admin_password and not 12 <= len(self.bootstrap_admin_password.encode("utf-8")) <= 72:
                # Raises ValueError('BOOTSTRAP_ADMIN_PASSWORD must be between 12 and 72 UTF-8 bytes').
                raise ValueError("BOOTSTRAP_ADMIN_PASSWORD must be between 12 and 72 UTF-8 bytes")
        # Returns self to the caller.
        return self

    @property
    # Defines the sqlalchemy database url function; arguments: self.
    def sqlalchemy_database_url(self) -> str:
        # Several hosting providers supply postgres:// or postgresql:// URLs.
        # Checks the condition self.database_url.startswith('postgres://').
        if self.database_url.startswith("postgres://"):
            # Returns self.database_url.replace('postgres://', 'postgresql+psycopg://', 1) to the caller.
            return self.database_url.replace("postgres://", "postgresql+psycopg://", 1)
        # Checks the condition self.database_url.startswith('postgresql://').
        if self.database_url.startswith("postgresql://"):
            # Returns self.database_url.replace('postgresql://', 'postgresql+psycopg://', 1) to the caller.
            return self.database_url.replace("postgresql://", "postgresql+psycopg://", 1)
        # Returns self.database_url to the caller.
        return self.database_url

    @property
    # Defines the cors origin list function; arguments: self.
    def cors_origin_list(self) -> list[str]:
        # Origins are exact matches: localhost and 127.0.0.1 are different browser origins.
        # Returns [o.strip() for o in self.cors_origins.split(',') if o.strip()] to the caller.
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    # Defines the country map function; arguments: self.
    def country_map(self) -> dict[str, str]:
        # Sets typed value {} on mapping.
        mapping: dict[str, str] = {}
        # Iterates over self.country_georegion_mapping.split(',') and assigns each item to pair.
        for pair in self.country_georegion_mapping.split(","):
            # Stores pair.strip().split(':') in parts.
            parts = pair.strip().split(":")
            # Checks the condition len(parts) == 2.
            if len(parts) == 2:
                # Stores parts[1].strip() in mapping[parts[0].strip()].
                mapping[parts[0].strip()] = parts[1].strip()
        # Returns mapping to the caller.
        return mapping


# Stores Settings() in settings.
settings = Settings()

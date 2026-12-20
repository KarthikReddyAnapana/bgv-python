# Imports os for use in this module.
import os

# Imports Session, SQLModel, create_engine, select from sqlmodel.
from sqlmodel import Session, SQLModel, create_engine, select

# Imports settings from config.
from .config import settings

# FastAPI may use a SQLite connection across worker threads; this setting is SQLite-specific.
# Stores {'check_same_thread': False} if settings.database_url.startswith('sqlite') else {} in _connect_args.
_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
# Stores create_engine(settings.sqlalchemy_database_url, connect_args=_connect_args, pool_pre_ping=True) in engine.
engine = create_engine(
    settings.sqlalchemy_database_url,
    connect_args=_connect_args,
    pool_pre_ping=True,
)


# Defines the get session function; arguments: none.
def get_session():
    # expire_on_commit=False keeps ORM objects readable for response serialization after commit
    # Uses the managed context for Session(engine, expire_on_commit=False).
    with Session(engine, expire_on_commit=False) as session:
        # Evaluates (yield session).
        yield session


# Defines the init db function; arguments: none.
def init_db() -> None:
    # Checks the condition not settings.is_production.
    if not settings.is_production:
        # Checks the condition settings.database_url.startswith('sqlite:///./').
        if settings.database_url.startswith("sqlite:///./"):
            # Executes os.makedirs('data', exist_ok=True).
            os.makedirs("data", exist_ok=True)
        # Executes SQLModel.metadata.create_all(engine).
        SQLModel.metadata.create_all(engine)
        # Checks the condition settings.app_env == 'development'.
        if settings.app_env == "development":
            # Executes _seed_development().
            _seed_development()
    # Checks the condition settings.bootstrap_admin_email and settings.bootstrap_admin_password.
    elif settings.bootstrap_admin_email and settings.bootstrap_admin_password:
        # Executes _provision_bootstrap_admin().
        _provision_bootstrap_admin()


# Defines the seed development function; arguments: none.
def _seed_development() -> None:
    # Imports datetime, timezone from datetime.
    from datetime import datetime, timezone

    # Imports Organization, User, UserRole from models.
    from .models import Organization, User, UserRole
    # Imports hash_password from security.
    from .security import hash_password

    # Uses the managed context for Session(engine).
    with Session(engine) as session:
        # Seed only an empty user table; startup does not reset existing users or passwords.
        # Checks the condition session.exec(select(User)).first().
        if session.exec(select(User)).first():
            # Returns control to the caller.
            return
        # Stores datetime.now(timezone.utc) in now.
        now = datetime.now(timezone.utc)
        # Stores Organization(name='Demo Corp', created_at=now, updated_at=now) in org.
        org = Organization(name="Demo Corp", created_at=now, updated_at=now)
        # Executes session.add(org).
        session.add(org)
        # Executes session.commit().
        session.commit()
        # Executes session.refresh(org).
        session.refresh(org)
        # Executes session.add_all([User(email='admin@demo.com', password_hash=hash_password('Password123!'), first_name='System', last_name='Admin', role=User.
        session.add_all(
            [
                User(
                    email="admin@demo.com",
                    password_hash=hash_password("Password123!"),
                    first_name="System",
                    last_name="Admin",
                    role=UserRole.SUPER_ADMIN.value,
                    organization_id=org.id,
                    enabled=True,
                    created_at=now,
                    updated_at=now,
                ),
                User(
                    email="hr@demo.com",
                    password_hash=hash_password("Password123!"),
                    first_name="HR",
                    last_name="User",
                    role=UserRole.PM.value,
                    organization_id=org.id,
                    ps_number="12345",
                    enabled=True,
                    created_at=now,
                    updated_at=now,
                ),
            ]
        )
        session.commit()


# Defines the provision bootstrap admin function; arguments: none.
def _provision_bootstrap_admin() -> None:
    from datetime import datetime, timezone

    from .models import Organization, User, UserRole
    from .security import hash_password

    with Session(engine) as session:
        # Stores settings.bootstrap_admin_email.strip().lower() in email.
        email = settings.bootstrap_admin_email.strip().lower()
        # Checks the condition session.exec(select(User).where(User.email == email)).first().
        if session.exec(select(User).where(User.email == email)).first():
            return
        # Checks the condition session.exec(select(User).where(User.role == UserRole.SUPER_ADMIN.value)).first().
        if session.exec(select(User).where(User.role == UserRole.SUPER_ADMIN.value)).first():
            return
        # Stores session.exec(select(Organization)).first() in organization.
        organization = session.exec(select(Organization)).first()
        now = datetime.now(timezone.utc)
        # Checks the condition organization is None.
        if organization is None:
            # Stores Organization(name='Default Organization', created_at=now, updated_at=now) in organization.
            organization = Organization(name="Default Organization", created_at=now, updated_at=now)
            # Executes session.add(organization).
            session.add(organization)
            # Executes session.flush().
            session.flush()
        # Executes session.add(User(email=email, password_hash=hash_password(settings.bootstrap_admin_password), first_name='Bootstrap', last_name='Administrat.
        session.add(
            User(
                email=email,
                password_hash=hash_password(settings.bootstrap_admin_password),
                first_name="Bootstrap",
                last_name="Administrator",
                role=UserRole.SUPER_ADMIN.value,
                organization_id=organization.id,
                enabled=True,
                created_at=now,
                updated_at=now,
            )
        )
        session.commit()

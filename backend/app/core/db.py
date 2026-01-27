from sqlmodel import Session, create_engine, select

from app import crud
from app.core.config import settings
from app.models import User, UserCreate

# Import circuit breaker for database protection
try:
    from monitoring.circuit_breaker import create_database_circuit_breaker
    db_circuit_breaker = create_database_circuit_breaker("database")
    CIRCUIT_BREAKER_AVAILABLE = True
except ImportError:
    db_circuit_breaker = None
    CIRCUIT_BREAKER_AVAILABLE = False

engine = create_engine(str(settings.SQLALCHEMY_DATABASE_URI))


def get_db_session() -> Session:
    """
    Get a database session with circuit breaker protection.

    Returns:
        SQLModel Session instance

    Raises:
        CircuitBreakerOpenException: If database circuit breaker is open
    """
    if CIRCUIT_BREAKER_AVAILABLE and db_circuit_breaker:
        return db_circuit_breaker.call(lambda: Session(engine))
    else:
        return Session(engine)


# make sure all SQLModel models are imported (app.models) before initializing DB
# otherwise, SQLModel might fail to initialize relationships properly
# for more details: https://github.com/fastapi/full-stack-fastapi-template/issues/28


def init_db(session: Session) -> None:
    # Tables should be created with Alembic migrations
    # But if you don't want to use migrations, create
    # the tables un-commenting the next lines
    # from sqlmodel import SQLModel

    # This works because the models are already imported and registered from app.models
    # SQLModel.metadata.create_all(engine)

    user = session.exec(
        select(User).where(User.email == settings.FIRST_SUPERUSER)
    ).first()
    if not user:
        user_in = UserCreate(
            email=settings.FIRST_SUPERUSER,
            password=settings.FIRST_SUPERUSER_PASSWORD,
            is_superuser=True,
        )
        user = crud.create_user(session=session, user_create=user_in)

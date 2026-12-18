from sqlalchemy import Engine, create_engine, event

from .models import Base


def _enable_foreign_keys(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def make_engine(db_path: str) -> Engine:
    engine = create_engine(f"sqlite:///{db_path}")
    # Runs for every new DBAPI connection in the pool.
    event.listen(engine, "connect", _enable_foreign_keys)
    return engine


def create_tables(engine: Engine) -> None:
    # Creates missing tables only; existing tables and data are left alone. No migrations.
    Base.metadata.create_all(engine)

from collections.abc import Generator
from db.schema import get_engine, get_session
from sqlalchemy.orm import Session


_engine = None


def get_engine_singleton(db_path: str = "lazy_pie.db"):
    global _engine
    if _engine is None:
        from db.schema import init_db
        _engine = init_db(db_path=db_path)
    return _engine


def get_db(db_path: str = "lazy_pie.db") -> Generator[Session, None, None]:
    engine = get_engine_singleton(db_path)
    session = get_session(engine)
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

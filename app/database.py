from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

settings.data_dir.mkdir(parents=True, exist_ok=True)

connect_args = {"check_same_thread": False} if settings.resolved_database_url.startswith("sqlite") else {}
engine = create_engine(settings.resolved_database_url, connect_args=connect_args)


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
    if settings.resolved_database_url.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def upgrade_rounds(dbapi_connection) -> None:
    """Name rounds that were saved when Pine Bend was the only course."""
    import json

    from app.course import all_courses

    known = set(all_courses())
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA table_info(rounds)")
    info = cursor.fetchall()
    if not info:
        return
    columns = {row[1] for row in info}
    if "course" not in columns:
        cursor.execute("ALTER TABLE rounds ADD COLUMN course VARCHAR(32) DEFAULT 'pine-bend'")
    cursor.execute("UPDATE rounds SET course = 'pine-bend' WHERE course IS NULL OR course = ''")
    if "state_json" not in columns and "state_json" not in {row[1] for row in info}:
        return
    cursor.execute("SELECT id, course, state_json FROM rounds")
    for round_id, course, raw in cursor.fetchall():
        chosen_col = course if course in known else None
        state = None
        if isinstance(raw, str) and raw:
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = None
            if isinstance(parsed, dict):
                state = parsed
        from_state = state.get("course") if state else None
        if from_state not in known:
            from_state = None
        chosen = from_state or chosen_col or "pine-bend"
        if state is not None and state.get("course") != chosen:
            state["course"] = chosen
            cursor.execute(
                "UPDATE rounds SET state_json = ? WHERE id = ?",
                (json.dumps(state, separators=(",", ":")), round_id),
            )
        if course != chosen:
            cursor.execute("UPDATE rounds SET course = ? WHERE id = ?", (chosen, round_id))


def ensure_round_courses() -> None:
    raw = engine.raw_connection()
    try:
        upgrade_rounds(raw)
        raw.commit()
    finally:
        raw.close()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

import aiosqlite

from app.config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    host TEXT NOT NULL,
    message TEXT NOT NULL,
    severity TEXT NOT NULL,
    probable_cause TEXT NOT NULL,
    suggested_action TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


async def init_db() -> None:
    async with aiosqlite.connect(settings.db_path) as db:
        await db.execute(SCHEMA)
        await db.commit()


async def insert_incident(incident: dict) -> int:
    async with aiosqlite.connect(settings.db_path) as db:
        cursor = await db.execute(
            """INSERT INTO incidents
               (source, host, message, severity, probable_cause, suggested_action, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                incident["source"],
                incident["host"],
                incident["message"],
                incident["severity"],
                incident["probable_cause"],
                incident["suggested_action"],
                incident["created_at"],
            ),
        )
        await db.commit()
        return cursor.lastrowid


async def get_incident(incident_id: int) -> dict | None:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM incidents WHERE id = ?", (incident_id,)
        ) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None


async def list_incidents(limit: int = 50) -> list[dict]:
    async with aiosqlite.connect(settings.db_path) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM incidents ORDER BY id DESC LIMIT ?", (limit,)
        ) as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]

#from sqlite3 import Row
from sqlite3 import Row
from typing import Iterable, Any, AsyncGenerator
from contextlib import asynccontextmanager

import aiosqlite
from aiosqlite import Row, Connection, Cursor

from config import settings
from custom_types import Quote, ChatSettings

class Database:
    def __init__(self, db_path: str) -> None:
        self.db_path: str = db_path

    # ==================================================================
    # Internal methods
    # ==================================================================

    @asynccontextmanager
    async def _connect(self) -> AsyncGenerator[Connection, Any]:
        db: aiosqlite.Connection = await aiosqlite.connect(self.db_path)
        db.row_factory = aiosqlite.Row

        await db.execute("PRAGMA foreign_keys = ON")
        await db.execute("PRAGMA synchronous = NORMAL")
        await db.execute("PRAGMA busy_timeout = 5000")

        try:
            yield db
        finally:
            await db.close()

    async def _execute(self, query: str, params: tuple = ()) -> int:
        async with self._connect() as db:
            cursor: Cursor = await db.execute(query, params)

            await db.commit()
            return cursor.rowcount

    async def _fetch_one(self, query: str, params: tuple = ()) -> Row | None:
        async with self._connect() as db:
            async with db.execute(query, params) as cursor:
                return await cursor.fetchone()

    async def _fetch_all(self, query: str, params: tuple = ()) -> Iterable[Row]:
        async with self._connect() as db:
            async with db.execute(query, params) as cursor:
                return await cursor.fetchall()

    async def _register_chat(
            self,
            db: aiosqlite.Connection,
            chat_id: int,
    ) -> None:
        await db.execute(
            """
            INSERT INTO chats (chat_id, time_zone, quote_time, autopost_enabled)
            VALUES (?, ?, ?, 0)
            ON CONFLICT(chat_id) DO NOTHING
            """,
            (chat_id, settings.default_timezone, settings.default_quote_time),
        )

    # ==================================================================
    # Methods for working with a database
    # ==================================================================

    async def open(self) -> None:
        async with self._connect() as db:
            await db.execute("PRAGMA journal_mode = WAL")

            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS chats (
                    chat_id          INTEGER PRIMARY KEY,
                    time_zone        TEXT    NOT NULL,
                    quote_time       TEXT    NOT NULL,
                    autopost_enabled INTEGER NOT NULL
                )
                """)

            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS quotes (
                    id           INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id      INTEGER NOT NULL,
                    quote_number INTEGER NOT NULL,
                    text         TEXT    NOT NULL,
                    author       TEXT    NOT NULL,
                    quote_date   TEXT,
                    created_by   INTEGER NOT NULL,
                    UNIQUE (chat_id, quote_number),
                    FOREIGN KEY (chat_id) REFERENCES chats(chat_id) ON DELETE CASCADE
                )
                """)

            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS quote_messages (
                    chat_id      INTEGER NOT NULL,
                    message_id   INTEGER NOT NULL,
                    quote_number INTEGER NOT NULL,
                    PRIMARY KEY (chat_id, message_id)
                )
                """)

            await db.commit()

    async def get_quote(self, chat_id: int, quote_number: int) -> Quote | None:
        row: Row | None = await self._fetch_one(
            "SELECT * FROM quotes WHERE chat_id = ? AND quote_number = ?",
            (chat_id, quote_number),
        )

        return Quote.from_row(row) if row else None

    async def get_count_quotes(self, chat_id: int) -> int:
        row: Row | None = await self._fetch_one(
            "SELECT COUNT(*) AS count FROM quotes WHERE chat_id = ?",
            (chat_id,),
        )

        return int(row["count"]) if row is not None else 0

    async def get_quotes_page(self, chat_id: int, page: int, limit: int = 5) -> list[Quote]:
        offset: int = max(page, 0) * limit
        rows: Iterable[Row] = await self._fetch_all(
            """
            SELECT *
            FROM quotes
            WHERE chat_id = ?
            ORDER BY quote_number ASC
            LIMIT ? OFFSET ?
            """,
            (chat_id, limit, offset),
        )

        return [Quote.from_row(row) for row in rows]

    async def get_random_quote(self, chat_id: int) -> Quote | None:
        row: Row | None = await self._fetch_one(
            "SELECT * FROM quotes WHERE chat_id = ? ORDER BY RANDOM() LIMIT 1",
            (chat_id,),
        )

        return Quote.from_row(row) if row else None

    async def add_quote(
            self,
            chat_id: int,
            text: str,
            author: str,
            created_by: int,
            quote_date: str | None = None,
    ) -> int:
        async with self._connect() as db:
            try:
                await db.execute("BEGIN IMMEDIATE")

                await self._register_chat(db, chat_id)

                async with db.execute(
                        """
                        INSERT INTO quotes (chat_id, quote_number, text, author, created_by, quote_date)
                        SELECT ?, COALESCE(MAX(quote_number), 0) + 1, ?, ?, ?, ?
                        FROM quotes
                        WHERE chat_id = ?
                        RETURNING quote_number
                        """,
                        (chat_id, text, author, created_by, quote_date, chat_id),
                ) as cursor:
                    row: Row | None = await cursor.fetchone()

                await db.commit()
            except Exception:
                await db.rollback()
                raise

        assert row is not None

        return int(row[0])

    async def update_quote_date(self, chat_id: int, quote_number: int, new_date: str) -> bool:
        affected: int = await self._execute(
            """
            UPDATE quotes
            SET quote_date = ?
            WHERE chat_id = ? AND quote_number = ?
            """,
            (new_date, chat_id, quote_number),
        )

        return affected > 0

    async def delete_quote(self, chat_id: int, quote_number: int) -> bool:
        affected: int = await self._execute(
            "DELETE FROM quotes WHERE chat_id = ? AND quote_number = ?",
            (chat_id, quote_number),
        )

        return affected > 0

    async def get_chat_settings(self, chat_id: int) -> ChatSettings | None:
        row: Row | None = await self._fetch_one("SELECT * FROM chats WHERE chat_id = ?", (chat_id,))

        return ChatSettings.from_row(row) if row else None

    async def set_chat_schedule(self, chat_id: int, time_zone: str, quote_time: str) -> None:
        await self._execute(
            """
            INSERT INTO chats (chat_id, time_zone, quote_time, autopost_enabled)
            VALUES (?, ?, ?, 0)
            ON CONFLICT(chat_id) DO UPDATE SET 
                time_zone = excluded.time_zone,
                quote_time = excluded.quote_time
            """,
            (chat_id, time_zone, quote_time),
        )

    async def set_chat_autopost(self, chat_id: int, enabled: bool) -> None:
        await self._execute(
            """
            INSERT INTO chats (chat_id, time_zone, quote_time, autopost_enabled)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET 
                autopost_enabled = excluded.autopost_enabled
            """,
            (chat_id, settings.default_timezone, settings.default_quote_time, int(enabled)),
        )

    async def get_autopost_chats(self) -> list[ChatSettings]:
        rows: Iterable[Row] = await self._fetch_all(
            """
            SELECT *
            FROM chats
            WHERE autopost_enabled = 1
            """
        )

        return [ChatSettings.from_row(row) for row in rows]

    async def save_quote_message(self, chat_id: int, message_id: int, quote_number: int) -> None:
        await self._execute(
            """
            INSERT INTO quote_messages (chat_id, message_id, quote_number)
            VALUES (?, ?, ?)
            ON CONFLICT(chat_id, message_id) DO UPDATE SET
                quote_number = excluded.quote_number
            """,
            (chat_id, message_id, quote_number),
        )

    async def get_quote_number_by_message(self, chat_id: int, message_id: int) -> int | None:
        row: Row | None = await self._fetch_one(
            "SELECT quote_number FROM quote_messages WHERE chat_id = ? AND message_id = ?",
            (chat_id, message_id),
        )

        return int(row["quote_number"]) if row else None
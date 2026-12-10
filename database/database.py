from contextlib import asynccontextmanager
from pathlib import Path
from typing import Iterable, Any, AsyncGenerator

import aiosqlite
from aiosqlite import Row, Connection

from config import settings
from constants import TelegramLimits, AppLimits
from models import Quote, ChatSettings, NewQuote, QuoteDate, TimeZone, QuoteTime, ChatId, QuoteNumber, PositiveInt


class Database:
    def __init__(self, db_path: Path) -> None:
        self._db_path: Path = db_path

    """""""""""""""""""""""""""
        Internal methods
    """""""""""""""""""""""""""

    @asynccontextmanager
    async def _connect(self) -> AsyncGenerator[Connection, Any]:
        db: aiosqlite.Connection = await aiosqlite.connect(self._db_path, isolation_level=None)

        try:
            db.row_factory = aiosqlite.Row

            await self._execute_on(db, "PRAGMA foreign_keys = ON")
            await self._execute_on(db, "PRAGMA synchronous = NORMAL")
            await self._execute_on(db, "PRAGMA busy_timeout = 5000")

            yield db
        finally:
            await db.close()

    @staticmethod
    async def _execute_on(db: Connection, query: str, params: tuple = ()) -> int:
        """Executes a request on an already open connection"""
        async with db.execute(query, params) as cursor:
            return cursor.rowcount

    async def _execute(self, query: str, params: tuple = ()) -> int:
        async with self._connect() as db:
            affected: int = await self._execute_on(db, query, params)

            await db.commit()

            return affected

    async def _fetch_one(self, query: str, params: tuple = ()) -> Row | None:
        async with self._connect() as db:
            async with db.execute(query, params) as cursor:
                return await cursor.fetchone()

    async def _fetch_all(self, query: str, params: tuple = ()) -> Iterable[Row]:
        async with self._connect() as db:
            async with db.execute(query, params) as cursor:
                return await cursor.fetchall()

    @staticmethod
    async def _register_chat(db: aiosqlite.Connection, chat_id: int) -> None:
        await Database._execute_on(db,
                                   """
                                   INSERT INTO chats (chat_id, time_zone, quote_time, autopost_enabled)
                                   VALUES (?, ?, ?, 0)
                                   ON CONFLICT(chat_id) DO NOTHING
                                   """,
                                   (chat_id, settings.default_timezone, settings.default_quote_time))

    """""""""""""""""""""""""""
        Methods for working with a database
    """""""""""""""""""""""""""

    async def open(self) -> None:
        if not self._db_path.exists():
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
            self._db_path.touch()

        async with self._connect() as db:
            async with db.execute("PRAGMA journal_mode = WAL"):
                await self._execute_on(db,
                                       f"""
                    CREATE TABLE IF NOT EXISTS chats (
                        chat_id             INTEGER PRIMARY KEY
                                                CONSTRAINT valid_chat_id CHECK (chat_id <> 0),
                        time_zone           TEXT    NOT NULL
                                                CONSTRAINT valid_time_zone CHECK (length(trim(time_zone)) BETWEEN 1 AND {int(AppLimits.MAX_TIMEZONE_LENGTH)}),
                        quote_time          TEXT    NOT NULL
                                                CONSTRAINT valid_quote_time CHECK (
                                                    length(quote_time) = 5
                                                    AND (quote_time GLOB '[0-1][0-9]:[0-5][0-9]'
                                                         OR quote_time GLOB '2[0-3]:[0-5][0-9]')
                                                ),
                        autopost_enabled    INTEGER NOT NULL
                                                CONSTRAINT valid_autopost CHECK (autopost_enabled IN (0, 1))
                    )
                    """)

                await self._execute_on(db,
                                       f"""
                    CREATE TABLE IF NOT EXISTS quotes (
                        id              INTEGER PRIMARY KEY AUTOINCREMENT,
                        chat_id         INTEGER NOT NULL
                                            CONSTRAINT valid_quote_chat_id CHECK (chat_id <> 0),
                        quote_number    INTEGER NOT NULL
                                            CONSTRAINT valid_quote_number CHECK (quote_number > 0),
                        quote_text      TEXT    NOT NULL
                                            CONSTRAINT valid_quote_text CHECK (length(trim(quote_text)) BETWEEN 1 AND {int(AppLimits.MAX_QUOTE_TEXT_LENGTH)}),
                        author_name     TEXT    NOT NULL
                                            CONSTRAINT valid_quote_author_name CHECK (length(trim(author_name)) BETWEEN 1 AND {int(TelegramLimits.MAX_AUTHOR_LENGTH)}),
                        author_id       INTEGER
                                            CONSTRAINT valid_quote_author_id CHECK (author_id IS NULL OR author_id > 0),
                        quote_date      TEXT
                                            CONSTRAINT valid_quote_date CHECK (
                                            quote_date IS NULL OR length(trim(quote_date)) BETWEEN 1 AND {int(AppLimits.MAX_QUOTE_DATE_LENGTH)}
                                            ),
                        created_by      INTEGER
                                            CONSTRAINT valid_created_by CHECK (created_by IS NULL OR created_by <> 0),
                        UNIQUE (chat_id, quote_number),
                        FOREIGN KEY (chat_id) REFERENCES chats(chat_id) ON DELETE CASCADE
                    )
                    """)

                await self._execute_on(db,
                                       """
                                       CREATE TABLE IF NOT EXISTS quote_messages (
                                           chat_id         INTEGER NOT NULL
                                                               CONSTRAINT valid_qm_chat_id CHECK (chat_id <> 0),
                                           message_id      INTEGER NOT NULL
                                                               CONSTRAINT valid_message_id CHECK (message_id > 0),
                                           quote_number    INTEGER NOT NULL
                                                               CONSTRAINT valid_qm_quote_number CHECK (quote_number > 0),
                                           PRIMARY KEY (chat_id, message_id),
                                           FOREIGN KEY (chat_id, quote_number)
                                           REFERENCES quotes(chat_id, quote_number) ON DELETE CASCADE
                                       )
                                       """)

                await db.commit()

    async def get_quote(self, chat_id: ChatId, quote_number: QuoteNumber) -> Quote | None:
        row: Row | None = await self._fetch_one(
            "SELECT * FROM quotes WHERE chat_id = ? AND quote_number = ?",
            (chat_id, quote_number),
        )

        return Quote.from_row(row) if row else None

    async def get_count_quotes(self, chat_id: ChatId) -> int:
        row: Row | None = await self._fetch_one(
            "SELECT COUNT(*) AS count FROM quotes WHERE chat_id = ?",
            (chat_id,),
        )

        return int(row["count"]) if row is not None else 0

    async def get_quotes_page(self, chat_id: ChatId, page: PositiveInt, limit: PositiveInt) -> list[Quote]:
        offset: PositiveInt = (page - 1) * limit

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

    async def get_random_quote(self, chat_id: ChatId) -> Quote | None:
        row: Row | None = await self._fetch_one(
            "SELECT * FROM quotes WHERE chat_id = ? ORDER BY RANDOM() LIMIT 1",
            (chat_id,),
        )

        return Quote.from_row(row) if row else None

    async def add_quote(self, new_quote: NewQuote) -> int:
        async with self._connect() as db:
            try:
                await db.execute("BEGIN IMMEDIATE")

                await self._register_chat(db, new_quote.chat_id)

                async with db.execute(
                        """
                        INSERT INTO quotes (chat_id, quote_number, quote_text, author_id, author_name, created_by, quote_date)
                        SELECT ?, COALESCE(MAX(quote_number), 0) + 1, ?, ?, ?, ?, ?
                        FROM quotes
                        WHERE chat_id = ?
                        RETURNING quote_number
                        """,
                        (new_quote.chat_id, new_quote.quote_text, new_quote.author_id, new_quote.author_name,
                         new_quote.created_by, new_quote.quote_date, new_quote.chat_id)
                ) as cursor:
                    row: Row | None = await cursor.fetchone()

                await db.commit()
            except Exception:
                await db.rollback()
                raise

        assert row is not None

        return int(row[0])

    async def update_quote_date(self, chat_id: ChatId, quote_number: QuoteNumber, new_date: QuoteDate) -> bool:
        affected: int = await self._execute(
            """
            UPDATE quotes
            SET quote_date = ?
            WHERE chat_id = ? AND quote_number = ?
            """,
            (new_date, chat_id, quote_number),
        )

        return affected > 0

    async def delete_quote(self, chat_id: ChatId, quote_number: QuoteNumber) -> bool:
        affected: int = await self._execute(
            "DELETE FROM quotes WHERE chat_id = ? AND quote_number = ?",
            (chat_id, quote_number),
        )

        return affected > 0

    async def get_chat_settings(self, chat_id: ChatId) -> ChatSettings | None:
        row: Row | None = await self._fetch_one("SELECT * FROM chats WHERE chat_id = ?", (chat_id,))

        return ChatSettings.from_row(row) if row else None

    async def set_chat_schedule(self, chat_id: ChatId, time_zone: TimeZone, quote_time: QuoteTime) -> None:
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

    async def set_chat_autopost(self, chat_id: ChatId, enabled: bool) -> None:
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

    async def save_quote_message(self, chat_id: ChatId, message_id: PositiveInt, quote_number: QuoteNumber) -> bool:
        affected: int = await self._execute(
            """
            INSERT INTO quote_messages (chat_id, message_id, quote_number)
            SELECT q.chat_id, ?, q.quote_number
            FROM quotes AS q
            WHERE q.chat_id = ? AND q.quote_number = ?
            ON CONFLICT(chat_id, message_id) DO UPDATE SET
                quote_number = excluded.quote_number
            """,
            (message_id, chat_id, quote_number),
        )

        return affected > 0

    async def get_quote_number_by_message(self, chat_id: ChatId, message_id: PositiveInt) -> int | None:
        row: Row | None = await self._fetch_one(
            "SELECT quote_number FROM quote_messages WHERE chat_id = ? AND message_id = ?",
            (chat_id, message_id),
        )

        return int(row["quote_number"]) if row else None

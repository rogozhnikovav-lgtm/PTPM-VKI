import sqlite3
from typing import Optional, List, Dict


class DatabaseRepository:
    """Репозиторий для работы с таблицей comments.

    Инкапсулирует соединение с SQLite и предоставляет CRUD-интерфейс.
    """

    MAX_NAME_LEN = 256
    MAX_MESSAGE_LEN = 8096

    def __init__(self, db_path: str = ":memory:") -> None:
        """Инициализирует соединение и создаёт таблицу comments.

        :param db_path: путь к файлу БД или ':memory:' для тестов.
        """
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row  # доступ к полям по имени
        self._create_table()

    def _create_table(self) -> None:
        """Создаёт таблицу comments, если её ещё нет."""
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS comments (
                id      INTEGER PRIMARY KEY,
                name    TEXT NOT NULL CHECK(length(name) <= 256),
                message TEXT NOT NULL CHECK(length(message) <= 8096)
            )
            """
        )
        self.conn.commit()

    # ------------------------------------------------------------------ #
    # Вспомогательные методы валидации
    # ------------------------------------------------------------------ #
    @staticmethod
    def _validate_int(value, field: str) -> None:
        if not isinstance(value, int) or isinstance(value, bool):
            raise TypeError(f"{field} должен быть int, получено {type(value).__name__}")

    def _validate_str(self, value, field: str, max_len: int) -> None:
        if not isinstance(value, str):
            raise TypeError(f"{field} должен быть str, получено {type(value).__name__}")
        if len(value) > max_len:
            raise ValueError(f"{field} превышает {max_len} символов (длина {len(value)})")

    @staticmethod
    def _row_to_dict(row: Optional[sqlite3.Row]) -> Optional[Dict]:
        return dict(row) if row is not None else None

    # ------------------------------------------------------------------ #
    # CRUD
    # ------------------------------------------------------------------ #
    def get_by_id(self, comment_id: int) -> Optional[Dict]:
        """Возвращает запись по ID или None."""
        self._validate_int(comment_id, "comment_id")
        cur = self.conn.execute(
            "SELECT id, name, message FROM comments WHERE id = ?", (comment_id,)
        )
        return self._row_to_dict(cur.fetchone())

    def get_by_name(self, username: str) -> List[Dict]:
        """Возвращает список записей пользователя username."""
        self._validate_str(username, "username", self.MAX_NAME_LEN)
        cur = self.conn.execute(
            "SELECT id, name, message FROM comments WHERE name = ? ORDER BY id",
            (username,),
        )
        return [dict(row) for row in cur.fetchall()]

    def add(self, comment_id: int, username: str, message: str) -> bool:
        """Добавляет запись. Возвращает True при успехе.

        Выбрасывает:
            TypeError  — при неверных типах;
            ValueError — при превышении длины строк;
            sqlite3.IntegrityError — при дублировании ID.
        """
        self._validate_int(comment_id, "comment_id")
        self._validate_str(username, "username", self.MAX_NAME_LEN)
        self._validate_str(message, "message", self.MAX_MESSAGE_LEN)

        self.conn.execute(
            "INSERT INTO comments (id, name, message) VALUES (?, ?, ?)",
            (comment_id, username, message),
        )
        self.conn.commit()
        return True

    def update(self, comment_id: int, new_message: str) -> bool:
        """Обновляет message по ID. Возвращает True при успехе.

        Возвращает False, если запись с таким ID не найдена.
        """
        self._validate_int(comment_id, "comment_id")
        self._validate_str(new_message, "new_message", self.MAX_MESSAGE_LEN)

        cur = self.conn.execute(
            "UPDATE comments SET message = ? WHERE id = ?", (new_message, comment_id)
        )
        self.conn.commit()
        return cur.rowcount > 0

    def delete(self, comment_id: int) -> bool:
        """Удаляет запись по ID. Возвращает True, если строка была удалена."""
        self._validate_int(comment_id, "comment_id")
        cur = self.conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
        self.conn.commit()
        return cur.rowcount > 0

    def close(self) -> None:
        self.conn.close()

    # Контекстный менеджер — удобно для тестов
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
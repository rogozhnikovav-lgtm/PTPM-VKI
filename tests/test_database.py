"""Тесты для DatabaseRepository (минимум по 2 кейса на метод)."""

import sqlite3
import unittest

from src.database import DatabaseRepository


class TestDatabaseRepository(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = DatabaseRepository(":memory:")

    def tearDown(self) -> None:
        self.repo.close()

    # ----------------------------- add ------------------------------- #
    def test_add_success(self):
        self.assertTrue(self.repo.add(1, "alice", "Hello"))
        row = self.repo.get_by_id(1)
        self.assertEqual(row, {"id": 1, "name": "alice", "message": "Hello"})

    def test_add_duplicate_raises(self):
        self.repo.add(1, "alice", "Hello")
        with self.assertRaises(sqlite3.IntegrityError):
            self.repo.add(1, "bob", "Another")

    def test_add_invalid_type(self):
        with self.assertRaises(TypeError):
            self.repo.add("1", "alice", "Hello")

    def test_add_too_long_message(self):
        with self.assertRaises(ValueError):
            self.repo.add(1, "alice", "x" * 8097)

    # -------------------------- get_by_id ---------------------------- #
    def test_get_by_id_success(self):
        self.repo.add(5, "user", "msg")
        self.assertEqual(self.repo.get_by_id(5)["name"], "user")

    def test_get_by_id_missing_returns_none(self):
        self.assertIsNone(self.repo.get_by_id(999))

    def test_get_by_id_invalid_type(self):
        with self.assertRaises(TypeError):
            self.repo.get_by_id("5")

    # ------------------------- get_by_name --------------------------- #
    def test_get_by_name_success(self):
        self.repo.add(1, "alice", "a")
        self.repo.add(2, "alice", "b")
        self.repo.add(3, "bob", "c")
        rows = self.repo.get_by_name("alice")
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r["name"] == "alice" for r in rows))

    def test_get_by_name_empty(self):
        self.assertEqual(self.repo.get_by_name("nobody"), [])

    # ---------------------------- update ----------------------------- #
    def test_update_success(self):
        self.repo.add(1, "alice", "old")
        self.assertTrue(self.repo.update(1, "new"))
        self.assertEqual(self.repo.get_by_id(1)["message"], "new")

    def test_update_missing_returns_false(self):
        self.assertFalse(self.repo.update(42, "new"))

    def test_update_too_long_raises(self):
        self.repo.add(1, "alice", "old")
        with self.assertRaises(ValueError):
            self.repo.update(1, "x" * 8097)

    # ---------------------------- delete ----------------------------- #
    def test_delete_success(self):
        self.repo.add(1, "alice", "msg")
        self.assertTrue(self.repo.delete(1))
        self.assertIsNone(self.repo.get_by_id(1))

    def test_delete_missing_returns_false(self):
        self.assertFalse(self.repo.delete(12345))


if __name__ == "__main__":
    unittest.main()
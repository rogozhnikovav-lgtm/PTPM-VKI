"""Тесты для ForumParser на основе локальной HTML-фикстуры (без сети)."""

import pathlib
import unittest

from src.database import DatabaseRepository
from src.parser import ForumParser

FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "sample_page.html"


class TestForumParser(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.html = FIXTURE.read_text(encoding="utf-8")
        cls.parser = ForumParser()

    # Тест 1: корректность извлечения всех валидных блоков
    def test_parse_html_extracts_all_valid_posts(self):
        data = self.parser.parse_html(self.html)
        ids = sorted(item["id"] for item in data)
        self.assertEqual(ids, [101, 202, 303])  # 404 отброшен — нет автора

    # Тест 2: сохранение HTML-разметки и логина автора
    def test_parse_html_preserves_markup_and_author(self):
        data = {item["id"]: item for item in self.parser.parse_html(self.html)}
        self.assertEqual(data[101]["name"], "alice")
        self.assertIn("<b>мир</b>", data[101]["message"])
        self.assertEqual(data[202]["name"], "bob")
        self.assertEqual(data[202]["message"], "Второе сообщение без тегов")

    # Тест 3: ID из ссылки ?comment_id=...
    def test_parse_html_extracts_id_from_link(self):
        data = {item["id"]: item for item in self.parser.parse_html(self.html)}
        self.assertIn(303, data)
        self.assertEqual(data[303]["name"], "carol")

    # Тест 4: save_to_db корректно пишет в БД и пропускает дубликаты
    def test_save_to_db(self):
        parsed = self.parser.parse_html(self.html)
        with DatabaseRepository(":memory:") as repo:
            self.assertEqual(self.parser.save_to_db(parsed, repo), 3)
            # Повторное сохранение — все дубликаты, 0 новых
            self.assertEqual(self.parser.save_to_db(parsed, repo), 0)
            self.assertEqual(len(repo.get_by_name("alice")), 1)


if __name__ == "__main__":
    unittest.main()
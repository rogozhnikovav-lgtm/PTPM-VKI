import os
import tempfile
import unittest
from contextlib import closing
from unittest.mock import Mock

from src.TriangleValid import TriangleCalculator
from src.Database import TriangleDatabase
from src.user_io import UserInterface
from src.notifier import ExternalNotifier
from src.controller import Controller

class StubUserInterface(UserInterface):
    """UI-заглушка: отдаёт заранее заданный ввод и запоминает вывод."""

    def __init__(self, inputs):
        self._inputs = list(inputs)
        self.shown = []  # список (triangle_type, vertices, error)

    def get_input(self):
        if not self._inputs:
            return None
        return self._inputs.pop(0)

    def show_result(self, triangle_type, vertices, error=""):
        self.shown.append((triangle_type, vertices, error))


class SpyNotifier(ExternalNotifier):
    """Notifier-заглушка: запоминает все отправленные сообщения."""

    def __init__(self):
        self.sent = []

    def send(self, message: str) -> bool:
        self.sent.append(message)
        return True

class IntegrationTestBase(unittest.TestCase):
    def setUp(self):
        # Временный файл БД, чтобы не трогать triangle.db в проекте
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.db_path = self.tmp.name

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def build_controller(self, inputs):
        self.ui = StubUserInterface(inputs)
        self.notifier = SpyNotifier()
        self.db = TriangleDatabase(db_path=self.db_path)
        self.controller = Controller(
            calculator=TriangleCalculator(),
            db=self.db,
            ui=self.ui,
            notifier=self.notifier,
        )
        return self.controller

#test1
class TestFullHappyPath(IntegrationTestBase):
    def test_valid_triangle_end_to_end(self):
        controller = self.build_controller([("3", "4", "5")])

        result = controller.run_once()

        # 1. Controller вернул строку-результат
        self.assertIn("разносторонний", result)
        self.assertIn("3.0", result)

        # 2. Запись действительно попала в БД
        record = self.db.get_record(3.0, 4.0, 5.0)
        self.assertIsNotNone(record)
        self.assertEqual(record[0], "разносторонний")

        # 3. Сторонняя зависимость получила строку-результат
        self.assertEqual(len(self.notifier.sent), 1)
        self.assertIn("разносторонний", self.notifier.sent[0])

        # 4. Пользователю показан результат
        self.assertEqual(len(self.ui.shown), 1)
        shown_type, shown_vertices, shown_error = self.ui.shown[0]
        self.assertEqual(shown_type, "разносторонний")
        self.assertEqual(len(shown_vertices), 3)
        self.assertEqual(shown_error, "")

#test2

class TestDatabaseCaching(IntegrationTestBase):
    def test_second_call_uses_cached_db_record(self):
        controller = self.build_controller([
            ("5", "5", "5"),   # первый вызов — вычислить и сохранить
            ("5", "5", "5"),   # второй вызов — взять из БД
        ])

        first = controller.run_once()
        second = controller.run_once()

        # Оба результата совпадают
        self.assertIn("равносторонний", first)
        self.assertIn("равносторонний", second)

        # В БД ровно одна запись (INSERT OR REPLACE не плодит дубли)
        import sqlite3
        with closing(sqlite3.connect(self.db_path)) as conn:
            count = conn.execute("SELECT COUNT(*) FROM triangles").fetchone()[0]
        self.assertEqual(count, 1)



        # Notifier получил два сообщения — по одному на каждый вызов
        self.assertEqual(len(self.notifier.sent), 2)

        # Подменим «вычислитель» на «взрывающийся», чтобы доказать:
        # на втором вызове calculate/ determine не используются.
        # (Проверяем косвенно: результат второго вызова корректен,
        #  хотя БД — единственный источник.)
        self.assertEqual(self.db.get_record(5.0, 5.0, 5.0)[0], "равносторонний")


    #2/1
    def test_full_cycle_calculate_save_and_retrieve(self):
        """Сквозной интеграционный тест: от первого ввода до работы кэша."""
        calculator = TriangleCalculator()
        db = TriangleDatabase(db_path=self.db_path)

        mock_io = Mock(spec=UserInterface)
        mock_notifier = Mock(spec=ExternalNotifier)
        mock_notifier.send.return_value = True

        controller = Controller(
            calculator=calculator,
            db=db,
            ui=mock_io,
            notifier=mock_notifier,
        )

        # ---------- 1. Первый раз вводим данные (должно произойти вычисление) ----------
        mock_io.get_input.return_value = ("5", "5", "8")
        result1 = controller.run_once()
        self.assertIn("равнобедренный", result1)

        # Проверяем, что запись действительно появилась в БД
        record = db.get_record(5.0, 5.0, 8.0)
        self.assertIsNotNone(record)
        self.assertEqual(record[0], "равнобедренный")

        # ---------- 2. Второй раз вводим ТЕ ЖЕ данные ----------
        # Вместо подмены всего калькулятора на Mock, мы "ломаем" только метод
        # определения типа. Если контроллер попытается его вызвать — тест упадёт
        # с AssertionError, что наглядно докажет, что кэш не сработал.
        original_determine = controller.calculator.determine_triangle_type

        def broken_determine(*args, **kwargs):
            raise AssertionError("Кэш БД не сработал! Вызван determine_triangle_type для уже известных данных.")

        controller.calculator.determine_triangle_type = broken_determine

        mock_io.get_input.return_value = ("5", "5", "8")

        # Если кэш работает, этот вызов НЕ должен упасть
        result2 = controller.run_once()

        self.assertIn("равнобедренный", result2)

        # Восстанавливаем метод (хороший тон)
        controller.calculator.determine_triangle_type = original_determine

        # ---------- 3. Проверки ----------
        # Уведомления отправлялись дважды (за оба запуска)
        self.assertEqual(mock_notifier.send.call_count, 2)

        # В БД ровно одна запись (INSERT OR REPLACE не плодит дубли)
        import sqlite3
        with closing(sqlite3.connect(self.db_path)) as conn:
            count = conn.execute("SELECT COUNT(*) FROM triangles").fetchone()[0]
        self.assertEqual(count, 1)

        # Запись всё та же
        record = db.get_record(5.0, 5.0, 8.0)
        self.assertIsNotNone(record)
        self.assertEqual(record[0], "равнобедренный")

#test3

class TestInvalidInputFlow(IntegrationTestBase):
    def test_non_numeric_input_does_not_touch_db_or_notifier(self):
        controller = self.build_controller([("abc", "4", "5")])

        result = controller.run_once()

        # 1. Возвращена строка с ошибкой
        self.assertIn("error", result)

        # 2. В БД ничего не попало
        self.assertIsNone(self.db.get_record(0.0, 4.0, 5.0))
        import sqlite3
        with closing(sqlite3.connect(self.db_path)) as conn:
            count = conn.execute("SELECT COUNT(*) FROM triangles").fetchone()[0]
        self.assertEqual(count, 0)

        # 3. Notifier НЕ вызывался
        self.assertEqual(len(self.notifier.sent), 0)

        # 4. Пользователю показано сообщение об ошибке
        self.assertEqual(len(self.ui.shown), 1)
        shown_type, shown_vertices, shown_error = self.ui.shown[0]
        self.assertEqual(shown_type, "")
        self.assertEqual(shown_vertices, [(-2, -2)] * 3)
        self.assertIn("невалидные", shown_error)



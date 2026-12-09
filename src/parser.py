from typing import Iterable, Optional, List, Dict
from urllib.parse import urlparse, parse_qs

import requests
from bs4 import BeautifulSoup

from .database import DatabaseRepository


class ForumParser:
    """Парсер страниц форума.

    Ожидает следующую структуру HTML (её же используем в фикстуре):

        <div class="post" id="post-123" data-comment-id="123">
            <span class="author">username</span>
            <div class="message">...HTML...</div>
        </div>
    """

    DEFAULT_HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0 Safari/537.36"
        ),
        "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
    }

    def __init__(self, headers: Optional[dict] = None, timeout: int = 10) -> None:
        self.headers = headers or self.DEFAULT_HEADERS
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(self.headers)

    # ------------------------------------------------------------------ #
    # Сетевой слой
    # ------------------------------------------------------------------ #
    def fetch_html(self, url: str) -> str:
        """Скачивает HTML страницы с заголовками и таймаутом."""
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        # requests сам определит кодировку, но на всякий случай:
        if response.encoding is None:
            response.encoding = response.apparent_encoding
        return response.text

    # ------------------------------------------------------------------ #
    # Парсинг
    # ------------------------------------------------------------------ #
    @staticmethod
    def _extract_comment_id(tag) -> Optional[int]:
        """Извлекает ID комментария из data-атрибута, id или ссылки."""
        # 1) data-атрибут
        data_id = tag.get("data-comment-id")
        if data_id and data_id.isdigit():
            return int(data_id)

        # 2) id="post-123"
        raw_id = tag.get("id", "")
        if raw_id.startswith("post-"):
            suffix = raw_id[len("post-"):]
            if suffix.isdigit():
                return int(suffix)

        # 3) ссылка с ?comment_id=123 или #comment-123
        link = tag.find("a", href=True)
        if link:
            href = link["href"]
            parsed = urlparse(href)
            qs = parse_qs(parsed.query)
            if "comment_id" in qs and qs["comment_id"][0].isdigit():
                return int(qs["comment_id"][0])
            if parsed.fragment.startswith("comment-"):
                frag = parsed.fragment[len("comment-"):]
                if frag.isdigit():
                    return int(frag)

        return None

    def parse_html(self, html: str) -> List[Dict]:
        """Парсит HTML-строку и возвращает список записей.

        Это отдельный метод (а не только внутри parse_page), чтобы тесты
        могли работать с фикстурой без сети.
        """
        soup = BeautifulSoup(html, "lxml")
        results: List[Dict] = []

        for post in soup.select("div.post"):
            comment_id = self._extract_comment_id(post)
            author_tag = post.select_one(".author")
            message_tag = post.select_one(".message")

            if comment_id is None or author_tag is None or message_tag is None:
                continue  # пропускаем некорректные блоки

            results.append(
                {
                    "id": comment_id,
                    "name": author_tag.get_text(strip=True),
                    # Сохраняем внутреннюю HTML-разметку сообщения
                    "message": message_tag.decode_contents().strip(),
                }
            )

        return results

    def parse_page(self, url: str) -> List[Dict]:
        """Скачивает страницу и возвращает распарсенные записи."""
        html = self.fetch_html(url)
        return self.parse_html(html)

    # ------------------------------------------------------------------ #
    # Сохранение в БД
    # ------------------------------------------------------------------ #
    def save_to_db(
        self, parsed_data: Iterable[Dict], repository: DatabaseRepository
    ) -> int:
        """Сохраняет записи в БД через репозиторий.

        Возвращает количество успешно добавленных записей.
        Дубликаты (sqlite3.IntegrityError) пропускаются.
        """
        import sqlite3

        added = 0
        for item in parsed_data:
            try:
                repository.add(item["id"], item["name"], item["message"])
                added += 1
            except sqlite3.IntegrityError:
                # запись с таким ID уже есть — пропускаем
                continue
        return added
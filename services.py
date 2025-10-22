import requests
import os
import tempfile
from datetime import datetime
from typing import Optional, Tuple


def download_pdf(pdf_url: str, filename: str) -> Optional[str]:
    """Скачивает PDF файл и возвращает путь к нему"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        response = requests.get(pdf_url, headers=headers, timeout=30)

        if response.status_code == 200:
            temp_dir = tempfile.gettempdir()
            filepath = os.path.join(temp_dir, filename)

            with open(filepath, 'wb') as f:
                f.write(response.content)

            return filepath
        return None

    except Exception:
        return None


def format_date_for_site(date_obj: datetime) -> Tuple[str, str]:
    """Преобразует дату в форматы для сайта"""
    months_ru = {
        1: "январь", 2: "февраль", 3: "март", 4: "апрель",
        5: "май", 6: "июнь", 7: "июль", 8: "август",
        9: "сентябрь", 10: "октябрь", 11: "ноябрь", 12: "декабрь"
    }

    months_ru_genitive = {
        1: "января", 2: "февраля", 3: "марта", 4: "апреля",
        5: "мая", 6: "июня", 7: "июля", 8: "августа",
        9: "сентября", 10: "октября", 11: "ноября", 12: "декабря"
    }

    month_name = months_ru[date_obj.month]
    date_str = f"{date_obj.day} {months_ru_genitive[date_obj.month]}"
    filename = f"menu_{date_obj.strftime('%Y-%m-%d')}.pdf"

    return month_name, date_str, filename


def parse_date_argument(date_str: str) -> Optional[datetime]:
    """Парсит строку с датой"""
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return None
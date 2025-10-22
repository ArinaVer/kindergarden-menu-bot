import pytest
from datetime import datetime
from unittest.mock import patch, mock_open
import services


class TestServices:

    def test_format_date_for_site(self):
        """Тест преобразования даты"""
        test_date = datetime(2025, 10, 16)
        month_name, date_str, filename = services.format_date_for_site(test_date)

        assert month_name == "октябрь"
        assert date_str == "16 октября"
        assert filename == "menu_2025-10-16.pdf"

    def test_parse_date_argument_valid(self):
        """Тест парсинга корректной даты"""
        result = services.parse_date_argument("2025-10-16")
        assert result == datetime(2025, 10, 16)

    def test_parse_date_argument_invalid(self):
        """Тест парсинга некорректной даты"""
        result = services.parse_date_argument("invalid-date")
        assert result is None

    @patch('services.requests.get')
    def test_download_pdf_success(self, mock_get):
        """Тест успешного скачивания PDF"""
        # Мокаем ответ сервера
        mock_response = mock_get.return_value
        mock_response.status_code = 200
        mock_response.content = b"fake pdf content"

        result = services.download_pdf("http://example.com/menu.pdf", "test.pdf")

        assert result is not None
        assert "test.pdf" in result
        mock_get.assert_called_once()

    @patch('services.requests.get')
    def test_download_pdf_failure(self, mock_get):
        """Тест неудачного скачивания PDF"""
        mock_response = mock_get.return_value
        mock_response.status_code = 404

        result = services.download_pdf("http://example.com/menu.pdf", "test.pdf")

        assert result is None

    @patch('services.requests.get')
    def test_download_pdf_exception(self, mock_get):
        """Тест исключения при скачивании"""
        mock_get.side_effect = Exception("Network error")

        result = services.download_pdf("http://example.com/menu.pdf", "test.pdf")

        assert result is None
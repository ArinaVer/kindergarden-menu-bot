import pytest
from unittest.mock import Mock, AsyncMock, patch
from telegram import Update, Message, Chat, User
from datetime import datetime
import bot  # ваш основной файл с ботом


class TestHandlers:

    def create_mock_update(self, text: str = "", user_id: int = 123):
        """Создает мок объект Update для тестов"""
        user = Mock(spec=User)
        user.id = user_id
        user.username = "test_user"

        chat = Mock(spec=Chat)
        chat.id = 456

        message = Mock(spec=Message)
        message.text = text
        message.chat = chat
        message.from_user = user
        message.reply_text = AsyncMock()
        message.reply_document = AsyncMock()

        update = Mock(spec=Update)
        update.effective_message = message
        update.effective_user = user

        return update, message

    @pytest.mark.asyncio
    async def test_start_command(self):
        """Тест команды /start"""
        update, message = self.create_mock_update()
        context = Mock()

        await bot.start_command(update, context)

        # Проверяем, что бот отправил приветственное сообщение
        message.reply_text.assert_called_once()
        call_args = message.reply_text.call_args[0][0]
        assert "Бот меню детского сада" in call_args

    @pytest.mark.asyncio
    async def test_menu_today_command_success(self):
        """Тест успешного выполнения /menu_today"""
        update, message = self.create_mock_update()
        context = Mock()

        # Мокаем функцию получения PDF
        with patch('bot.get_kindergarten_menu_pdf') as mock_get_pdf:
            mock_get_pdf.return_value = ("/tmp/test.pdf", "test.pdf")

            await bot.menu_today_command(update, context)

            # Проверяем, что бот отправил документ
            message.reply_document.assert_called_once()
            mock_get_pdf.assert_called_once()

    @pytest.mark.asyncio
    async def test_menu_today_command_failure(self):
        """Тест когда меню не найдено"""
        update, message = self.create_mock_update()
        context = Mock()

        with patch('bot.get_kindergarten_menu_pdf') as mock_get_pdf:
            mock_get_pdf.return_value = (None, None)

            await bot.menu_today_command(update, context)

            # Проверяем, что бот отправил сообщение об ошибке
            message.reply_text.assert_called()
            call_args = message.reply_text.call_args[0][0]
            assert "Не удалось найти" in call_args

    @pytest.mark.asyncio
    async def test_menu_command_with_date(self):
        """Тест команды /menu с датой"""
        update, message = self.create_mock_update()
        context = Mock()
        context.args = ["2025-10-16"]

        with patch('bot.get_kindergarten_menu_pdf') as mock_get_pdf:
            mock_get_pdf.return_value = ("/tmp/test.pdf", "test.pdf")

            await bot.menu_command(update, context)

            mock_get_pdf.assert_called_once()
            called_date = mock_get_pdf.call_args[0][0]
            assert called_date == datetime(2025, 10, 16).date()

    @pytest.mark.asyncio
    async def test_menu_command_invalid_date(self):
        """Тест команды /menu с некорректной датой"""
        update, message = self.create_mock_update()
        context = Mock()
        context.args = ["invalid-date"]

        await bot.menu_command(update, context)

        message.reply_text.assert_called()
        call_args = message.reply_text.call_args[0][0]
        assert "Неверный формат даты" in call_args
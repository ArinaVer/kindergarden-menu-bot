import logging
import requests
import os
from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import tempfile
import time

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8'),  # Запись в файл
        logging.StreamHandler()  # Вывод в консоль
    ]
)
logger = logging.getLogger(__name__)


# Токен бота
BOT_TOKEN = "INSERT TOKEN HERE"


def download_pdf(pdf_url, filename):
    """Скачивает PDF файл и возвращает путь к нему"""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        # Вариант 1: Без stream (проще)
        response = requests.get(pdf_url, headers=headers, timeout=30)

        if response.status_code == 200:
            # Создаем временный файл
            temp_dir = tempfile.gettempdir()
            filepath = os.path.join(temp_dir, filename)

            with open(filepath, 'wb') as f:
                f.write(response.content)

            file_size = os.path.getsize(filepath)
            logger.info(f"PDF скачан: {filepath} ({file_size} байт)")
            return filepath
        else:
            logger.error(f"Ошибка скачивания PDF: {response.status_code}")
            return None

    except Exception as e:
        logger.error(f"Ошибка при скачивании PDF: {e}")
        return None


def get_kindergarten_menu_pdf(date_obj):
    """
    Получает PDF файл меню детского сада для указанной даты
    Возвращает путь к файлу и название
    """
    # Словари для преобразования даты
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

    # Преобразуем дату в нужные форматы
    month_name = months_ru[date_obj.month]
    date_str = f"{date_obj.day} {months_ru_genitive[date_obj.month]}"
    filename = f"меню_детский_сад_{date_obj.strftime('%Y-%m-%d')}.pdf"

    chrome_options = Options()
    chrome_options.add_argument("--headless")
    driver = webdriver.Chrome(options=chrome_options)

    try:
        driver.get("https://sch2100.mskobr.ru/roditelyam/vse-voprosi-o-pitanii")
        time.sleep(3)

        # Раскрываем основное меню
        menu_2025 = driver.find_element(By.XPATH, "//span[contains(text(), 'меню 2025г.')]")
        driver.execute_script("arguments[0].click();", menu_2025)
        time.sleep(2)

        # Раскрываем нужный месяц
        month_element = driver.find_element(By.XPATH, f"//span[contains(text(), '{month_name}')]")
        driver.execute_script("arguments[0].click();", month_element)
        time.sleep(2)

        # Раскрываем детский сад
        kindergarten = driver.find_element(By.XPATH, "//span[contains(text(), 'детский сад')]")
        driver.execute_script("arguments[0].click();", kindergarten)
        time.sleep(2)

        # Ищем ссылку по указанной дате
        wait = WebDriverWait(driver, 10)
        date_element = wait.until(
            EC.presence_of_element_located((By.XPATH, f"//span[contains(text(), '{date_str}')]"))
        )

        pdf_url = date_element.find_element(By.XPATH, "./parent::a").get_attribute("href")

        # Преобразуем в абсолютную ссылку если нужно
        if pdf_url.startswith('/'):
            pdf_url = 'https://sch2100.mskobr.ru' + pdf_url

        logger.info(f"Найдена ссылка для {date_str}: {pdf_url}")

        # Скачиваем PDF
        filepath = download_pdf(pdf_url, filename)

        return filepath, filename

    except TimeoutException:
        logger.warning(f"Элемент с датой '{date_str}' не найден на странице")
        return None, None
    except NoSuchElementException as e:
        logger.error(f"Не удалось найти элемент: {e}")
        return None, None
    except Exception as e:
        logger.error(f"Ошибка при поиске меню: {e}")
        return None, None
    finally:
        driver.quit()


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    welcome_text = """
    🍽️ <b>Бот меню детского сада</b>

    Доступные команды:
    /menu - меню на завтра
    /menu YYYY-MM-DD - меню на конкретную дату
    /menu_today - меню на сегодня

    <b>Примеры:</b>
    /menu 2025-10-16
    /menu 2025-12-25
        """
    await update.message.reply_text(welcome_text, parse_mode='HTML')


async def menu_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /menu"""

    user_id = update.effective_user.id
    username = update.effective_user.username

    logger.info(f"Пользователь {username} (ID: {user_id}) запросил меню")

    try:
        # Если передана дата как аргумент
        if context.args:
            date_str = context.args[0]
            try:
                target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            except ValueError:
                await update.effective_message.reply_text(
                    "❌ Неверный формат даты. Используйте: ГГГГ-ММ-ДД\nНапример: /menu 2025-10-16")
                return
        else:
            # Если дата не указана - берем завтра
            target_date = (datetime.now() + timedelta(days=1)).date()

        await update.effective_message.reply_text(f"🔍 Ищу меню на {target_date.strftime('%d.%m.%Y')}...")

        # Получаем PDF файл
        filepath, filename = get_kindergarten_menu_pdf(target_date)

        if filepath and os.path.exists(filepath):
            # Отправляем PDF файл
            with open(filepath, 'rb') as pdf_file:
                await update.effective_message.reply_document(
                    document=pdf_file,
                    filename=filename,
                    caption=f"🍽️ Меню детского сада на {target_date.strftime('%d.%m.%Y')}"
                )

            # Удаляем временный файл
            try:
                os.remove(filepath)
                logger.info(f"Временный файл удален: {filepath}")
            except Exception as e:
                logger.error(f"Ошибка удаления временного файла: {e}")

        else:
            await update.effective_message.reply_text(f"❌ Не удалось найти меню на {target_date.strftime('%d.%m.%Y')}")

    except Exception as e:
        logger.error(f"Ошибка в menu_command: {e}")
        if update.effective_message:
            await update.effective_message.reply_text("❌ Произошла ошибка при поиске меню")


async def menu_today_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /menu_today"""
    try:
        target_date = datetime.now().date()
        await update.effective_message.reply_text(f"🔍 Ищу меню на сегодня ({target_date.strftime('%d.%m.%Y')})...")

        # Получаем PDF файл
        filepath, filename = get_kindergarten_menu_pdf(target_date)

        if filepath and os.path.exists(filepath):
            # Отправляем PDF файл
            with open(filepath, 'rb') as pdf_file:
                await update.effective_message.reply_document(
                    document=pdf_file,
                    filename=filename,
                    caption=f"🍽️ Меню детского сада на сегодня ({target_date.strftime('%d.%m.%Y')})"
                )

            # Удаляем временный файл
            try:
                os.remove(filepath)
                logger.info(f"Временный файл удален: {filepath}")
            except Exception as e:
                logger.error(f"Ошибка удаления временного файла: {e}")

        else:
            await update.effective_message.reply_text("❌ Не удалось найти меню на сегодня")

    except Exception as e:
        logger.error(f"Ошибка в menu_today_command: {e}")
        if update.effective_message:
            await update.effective_message.reply_text("❌ Произошла ошибка при поиске меню")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений"""
    text = update.effective_message.text

    # Пытаемся распознать дату в сообщении
    try:
        target_date = datetime.strptime(text, "%Y-%m-%d").date()
        await update.effective_message.reply_text(f"🔍 Ищу меню на {target_date.strftime('%d.%m.%Y')}...")

        # Получаем PDF файл
        filepath, filename = get_kindergarten_menu_pdf(target_date)

        if filepath and os.path.exists(filepath):
            # Отправляем PDF файл
            with open(filepath, 'rb') as pdf_file:
                await update.effective_message.reply_document(
                    document=pdf_file,
                    filename=filename,
                    caption=f"🍽️ Меню детского сада на {target_date.strftime('%d.%m.%Y')}"
                )

            # Удаляем временный файл
            try:
                os.remove(filepath)
            except Exception as e:
                logger.error(f"Ошибка удаления временного файла: {e}")

        else:
            await update.effective_message.reply_text(f"❌ Меню на {target_date.strftime('%d.%m.%Y')} не найдено")

    except ValueError:
        # Если не удалось распознать дату
        help_text = "🤖 Я понимаю даты в формате ГГГГ-ММ-ДД\n\nПримеры:\n2025-10-16\n2025-12-25\n\nИли используйте команды:\n/menu - меню на завтра\n/menu_today - меню на сегодня"
        await update.effective_message.reply_text(help_text)


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик ошибок"""
    logger.error(f"Ошибка: {context.error}", exc_info=context.error)

    if update and update.effective_message:
        await update.effective_message.reply_text("❌ Произошла непредвиденная ошибка")


def main():
    """Запуск бота"""
    # Создаем Application
    application = Application.builder().token(BOT_TOKEN).build()

    # Добавляем обработчики
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("menu", menu_command))
    application.add_handler(CommandHandler("menu_today", menu_today_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    # Обработчик ошибок
    application.add_error_handler(error_handler)

    # Запускаем бота
    print("🤖 Бот запущен...")
    application.run_polling()


if __name__ == "__main__":
    main()
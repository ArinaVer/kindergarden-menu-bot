# bot.py
import time
from KinderGardenBot import main

if __name__ == "__main__":
    while True:
        try:
            main()
        except Exception as e:
            print(f"Бот упал с ошибкой: {e}")
            print("Перезапуск через 10 секунд...")
            time.sleep(10)
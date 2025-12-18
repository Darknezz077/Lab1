# client.py
"""
Простой клиент для проверки работы приложения.
"""
import requests
import sys


def test_basic():
    """Проверка доступности приложения."""
    try:
        print("Тестирование веб-приложения...")

        # Проверяем главную страницу
        response = requests.get('http://localhost:5000/', timeout=5)
        print(f"✓ Главная страница: {response.status_code}")

        # Простая проверка
        if response.status_code == 200:
            print("✓ Приложение работает корректно")
            return 0
        else:
            print("✗ Ошибка при загрузке страницы")
            return 1

    except Exception as e:
        print(f"✗ Ошибка подключения: {e}")
        return 1


if __name__ == '__main__':
    exit_code = test_basic()
    sys.exit(exit_code)
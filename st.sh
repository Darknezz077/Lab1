#!/bin/bash
# st.sh - скрипт для тестирования Flask приложения
# Вызывается из GitHub Actions

set -e  # Выход при ошибке

echo "======================================="
echo "       ТЕСТИРОВАНИЕ FLASK ПРИЛОЖЕНИЯ"
echo "======================================="
echo "Время: $(date)"
echo "Директория: $(pwd)"
echo "Python: $(python --version)"
echo "======================================="

# Проверяем наличие необходимых файлов
REQUIRED_FILES="app.py wsgi.py client.py"
for file in $REQUIRED_FILES; do
    if [ ! -f "$file" ]; then
        echo "❌ Ошибка: файл $file не найден"
        exit 1
    fi
done
echo "✅ Все необходимые файлы найдены"

# 1. Запускаем Gunicorn в фоновом режиме
echo ""
echo "1. ЗАПУСК GUNICORN..."
gunicorn --bind 127.0.0.1:5000 wsgi:app \
    --workers 1 \
    --timeout 30 \
    --log-level info \
    --access-logfile gunicorn_access.log \
    --error-logfile gunicorn_error.log \
    --daemon

APP_PID=$!
echo "PID процесса: $APP_PID"

# 2. Ждём запуск приложения
echo ""
echo "2. ОЖИДАНИЕ ЗАПУСКА ПРИЛОЖЕНИЯ..."
for i in {1..30}; do
    if curl -s -f http://127.0.0.1:5000/ > /dev/null; then
        echo "✅ Приложение запущено (попытка $i/30)"
        break
    fi
    echo "  Ожидание... ($i/30)"
    sleep 1

    if [ $i -eq 30 ]; then
        echo "❌ Ошибка: приложение не запустилось за 30 секунд"
        echo "Логи Gunicorn:"
        cat gunicorn_error.log 2>/dev/null || echo "Логи не найдены"
        kill $APP_PID 2>/dev/null || true
        exit 1
    fi
done

# 3. Запускаем тесты
echo ""
echo "3. ЗАПУСК ТЕСТОВ ИЗ client.py..."
python3 client.py
TEST_RESULT=$?

if [ $TEST_RESULT -eq 0 ]; then
    echo "✅ Тесты пройдены успешно"
else
    echo "❌ Тесты завершились с ошибкой (код: $TEST_RESULT)"
fi

# 4. Дополнительные проверки API
echo ""
echo "4. ДОПОЛНИТЕЛЬНЫЕ ПРОВЕРКИ API..."
echo "  Тест главной страницы..."
curl -f http://127.0.0.1:5000/ && echo " ✅ OK" || echo " ❌ FAIL"

echo "  Тест страницы /data_to..."
curl -f http://127.0.0.1:5000/data_to && echo " ✅ OK" || echo " ❌ FAIL"

# 5. Останавливаем приложение
echo ""
echo "5. ОСТАНОВКА ПРИЛОЖЕНИЯ..."
kill -TERM $APP_PID 2>/dev/null || true
sleep 2

# Проверяем, что процесс завершился
if ps -p $APP_PID > /dev/null 2>&1; then
    echo "⚠️ Процесс ещё жив, принудительно завершаем..."
    kill -9 $APP_PID 2>/dev/null || true
fi

echo ""
echo "======================================="
echo "ИТОГОВЫЙ КОД ЗАВЕРШЕНИЯ: $TEST_RESULT"
echo "======================================="

exit $TEST_RESULT
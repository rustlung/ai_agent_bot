# AI Agent Telegram Bot (Учебный проект)

## Требования

- Windows PowerShell
- Python 3.10 (рекомендуется для совместимости зависимостей)

## Установка Python 3.10 (Windows PowerShell)

```
winget install --id Python.Python.3.10 -e
```

После установки закройте и откройте PowerShell заново.

## Виртуальная среда Python 3.10

Создание и активация venv:

```
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Установка зависимостей в активированной среде:

```
pip install -r requirements.txt
```

## Быстрый старт

1. Установите зависимости:
   ```
   pip install -r requirements.txt
   ```
2. Создайте `.env` на основе `.env.example` и заполните ключи.
3. Запустите бота:
   ```
   python bot.py
   ```

## Возможности

- Поиск в интернете (DuckDuckGo)
- Погода через Open-Meteo (геокодинг → прогноз)
- Курсы валют и криптовалют
- Чтение и запись файлов в проекте
- Безопасные вычисления
- Сохранение краткого резюме диалогов в `memory/memory.json`

## Примеры запросов

- "Найди последние новости про SpaceX"
- "Погода в Berlin на сегодня"
- "Курс USD, EUR и GBP к RUB"
- "Цена bitcoin в USD"
- "Посчитай (1250 * 1.17) / 3.5"
- "Прочитай файл README.md"
- "Запиши файл notes.txt|Привет, это тест"

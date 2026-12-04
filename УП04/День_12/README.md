# Эксплуатационная документация

## Цель работы
Подготовить комплект эксплуатационных документов для техника, который впервые получает проект ИИ-помощника по созданию и психологическому анализу персонажей.

## Состав комплекта

| Файл | Содержание |
|---|---|
| `passport.md` | Паспорт системы: назначение, модель, поставщик, программная среда, состав проекта, внешние сервисы и требования |
| `operation.md` | Инструкция эксплуатации: получение проекта, проверка Docker, настройка `.env`, сборка, запуск и завершение работы |
| `recovery.md` | Инструкция резервирования и восстановления проекта в отдельный каталог |
| `troubleshooting.md` | Таблица типовых неисправностей, способов проверки и действий по устранению |

## Проверка документации

- Проверка инструкции одногруппником: не проводилась

- Самостоятельная проверка: в ходе самостоятельной проверки, выявились следующие замечания по командам 
1. "sudo docker compose -p up04-restore build" - была показана сетевая ошибка подключения к Docker Hub (TLS handshake timeout)
2. "sudo docker compose -p up04-restore run --rm agent" - ошибка UnicodeEncodeError: 'utf-8' codec can't encode character '\udcd0' in position 6713: surrogates not allowed

- Исправления по замечаниям: 
1. sudo systemctl restart docker - позволяет перезапустить Docker
2. Ошибка успешно исправлена в ходе изменения main.py

После импортов добавлено
```bash
def clean_text(text: str) -> str:
    return text.encode('utf-8', errors='ignore').decode('utf-8')
```
Затем применяем к character_data, restriction, desired_result, genre, answer_format
```bash
character_data = clean_text(input("Опиши персонажа или идею для нового персонажа: ").strip())
restriction = clean_text(input("Какие ограничения нужно учитывать? ").strip())
desired_result = clean_text(input("Что ты хочешь получить от ИИ-помощника? ").strip())
genre = clean_text(input("В каком жанре создать персонажа? ").strip())

print("\nВыбери формат ответа:")
print("1 - краткий ответ")
print("2 - пошаговый ответ")

answer_format = clean_text(input("Введи 1 или 2: ").strip())
```

И так же после request добавлено
```bash
print("Отправляем запрос...")

def deep_clean(obj):
    if isinstance(obj, str):
        return obj.encode('utf-8', errors='ignore').decode('utf-8')
    elif isinstance(obj, list):
        return [deep_clean(item) for item in obj]
    elif isinstance(obj, dict):
        return {k: deep_clean(v) for k, v in obj.items()}
    else:
        return obj

request_dict = request.model_dump()
cleaned_request_dict = deep_clean(request_dict)
cleaned_request = ChatCompletionRequest(**cleaned_request_dict)
```
Затем проводим команду
```bash
sudo docker compose -p up04-restore build
```

И запускаем агент снова

- Оставшиеся ограничения: для работы агента требуется доступ к GigaChat API и локально настроенные переменные `.env`; фактические версии Docker и Compose следует сверять с установленной средой.

## Результат
Подготовлен первый комплект эксплуатационной документации: паспорт системы, инструкция эксплуатации, инструкция резервирования и восстановления, а также руководство по устранению типовых неисправностей.

Документы предназначены для размещения в `УП04/День_12`. Исходный код агента, `Dockerfile` и `compose.yaml` остаются в `УП01/AI-Agent`.
import json
import re

from rag import ask, rag_answer


# Возможные противоречия между характером и поступками.
# Совпадение является поводом для анализа, а не доказательством.

CONTRADICTIONS = [
    ("честн", ("лж", "обман"), "Честность и намеренная ложь"),
    ("доверчив", ("подозр", "недовер"), "Доверчивость и недоверие"),
    ("спокойн", ("вспыльчив", "импульсив"), "Спокойствие и вспыльчивость"),
    ("заботлив", ("равнодуш", "безразлич"), "Заботливость и равнодушие"),
    ("смел", ("трус", "боязлив"), "Смелость и трусость"),
    ("терпелив", ("нетерпелив", "раздражитель"), "Терпение и нетерпеливость"),
    ("решительн", ("нерешительн", "сомнева"), "Решительность и нерешительность"),
    ("замкнут", ("общительн", "открыт"), "Замкнутость и общительность"),
    ("эгоист", ("самоотверж", "жертв"), "Эгоизм и самоотверженность"),
    ("справедлив", ("несправедлив", "жесток"), "Справедливость и несправедливый поступок"),
]


def normalize(text):
    return text.lower().replace("ё", "е")


def analyze_contradictions(traits, actions):
    traits = normalize(traits)
    actions = normalize(actions)

    found = []

    for trait_root, action_roots, description in CONTRADICTIONS:
        trait_present = trait_root in traits

        action_present = any(
            root in actions for root in action_roots
        )

        if trait_present and action_present:
            found.append(description)

    if not found:
        return (
            "Автоматический поиск не обнаружил явных "
            "противоречий. Это не доказывает их отсутствие. "
            "Для более точного анализа необходим контекст."
        )

    result = "Обнаружены возможные противоречия:\n"

    for item in found:
        result += f"- {item}\n"

    result += (
        "\nВажно: совпадение не доказывает "
        "непоследовательность персонажа. "
        "Причины поступка не определяются без "
        "дополнительных сведений."
    )

    return result


def parse_json(call_text):
    """Извлекает JSON даже из ответа с дополнительным текстом."""

    if not isinstance(call_text, str) or not call_text.strip():
        raise ValueError("Получен пустой ответ модели")

    # Удаляем возможные Markdown-ограждения.
    call_text = re.sub(
        r"```(?:json)?|```",
        "",
        call_text,
        flags=re.IGNORECASE
    ).strip()

    # Ищем JSON-объект.
    match = re.search(r"\{.*\}", call_text, re.DOTALL)

    if not match:
        raise ValueError("В ответе не найден JSON")

    result = json.loads(match.group())

    if not isinstance(result, dict):
        raise ValueError("Ожидался объект JSON")

    return result


def fallback_tool(question):
    """
    Запасной выбор инструмента, если модель
    вернула некорректный JSON.
    """

    text = normalize(question)

    if (
        "противореч" in text
        or "психологический анализ" in text
        or "сравнить характер" in text
    ):
        return "analyze_contradictions"

    return "search"


def extract_fallback(question):
    """
    Простое извлечение черт и поступков,
    если модель не смогла вернуть JSON.
    """

    text = question

    if "Исходные данные:" in text:
        text = text.split("Исходные данные:", 1)[1]

    if "Жанр:" in text:
        text = text.split("Жанр:", 1)[0]

    parts = re.split(
        r"\b(?:однако|но|при этом)\b",
        text,
        maxsplit=1,
        flags=re.IGNORECASE
    )

    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()

    return "", ""


def run_agent(client, question):

    rules = """
Ты выбираешь один из двух инструментов.

1. search — поиск информации в базе знаний.
Используй для вопросов о психологических понятиях,
архетипах, создании персонажей и материалах базы.

2. analyze_contradictions — поиск возможных
противоречий между чертами характера и поступками.

Если пользователь просит найти противоречия,
выбирай analyze_contradictions.

Извлекай только явно указанные сведения:
- traits — черты характера;
- actions — поступки персонажа.

Не придумывай мотивы, чувства и обстоятельства.

Если информации недостаточно, передай пустые строки.

Верни строго один JSON-объект без пояснений.

Пример:
{
    "tool": "analyze_contradictions",
    "traits": "Персонаж честный и доверчивый",
    "actions": "Персонаж намеренно обманул друга"
}

Для поиска:
{"tool": "search"}
"""

    # Пытаемся получить выбор инструмента от модели.
    try:
        call_text = ask(client, rules, question)
        call = parse_json(call_text)

    except (ValueError, json.JSONDecodeError):
        # Если JSON некорректен, используем запасной вариант.
        tool = fallback_tool(question)

        if tool == "search":
            answer, sources = rag_answer(client, question)
            return "search", answer, sources

        traits, actions = extract_fallback(question)

        if not traits or not actions:
            return (
                "analyze_contradictions",
                "Недостаточно информации для анализа. "
                "Необходимо указать хотя бы одну черту "
                "характера и конкретный поступок персонажа.",
                []
            )

        result = analyze_contradictions(traits, actions)

        return "analyze_contradictions", result, []

    # Проверяем выбранный инструмент.
    tool = call.get("tool")

    if tool == "search":
        answer, sources = rag_answer(client, question)
        return "search", answer, sources

    if tool == "analyze_contradictions":

        traits = call.get("traits", "")
        actions = call.get("actions", "")

        if not isinstance(traits, str):
            traits = ""

        if not isinstance(actions, str):
            actions = ""

        if not traits.strip() or not actions.strip():
            return (
                "analyze_contradictions",
                "Недостаточно информации для анализа. "
                "Необходимо указать черты характера "
                "и конкретные поступки персонажа.",
                []
            )

        result = analyze_contradictions(traits, actions)

        return "analyze_contradictions", result, []

    # Если модель вернула неизвестный инструмент.
    return (
        "error",
        "Не удалось определить подходящий инструмент. "
        "Попробуйте переформулировать запрос.",
        []
    )
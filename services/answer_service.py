import logging
from services.exceptions import LLMResponseParseError

logger = logging.getLogger(__name__)


def parse_response(response):
    """Извлекает текст ответа из response объекта GigaChat API.

    Проверяет структуру:
        response.json()["choices"][0]["message"]["content"]

    Raises:
        LLMResponseParseError: если структура ответа некорректна.
    """
    try:
        data = response.json()
    except Exception as e:
        raise LLMResponseParseError(f"Не удалось распарсить JSON ответа: {e}") from e

    try:
        choices = data["choices"]
        if not choices:
            raise LLMResponseParseError("Поле 'choices' пусто")
        message = choices[0]["message"]
        content = message["content"]
        if not content:
            raise LLMResponseParseError("Поле 'content' пустое")
        return content.strip()
    except KeyError as e:
        raise LLMResponseParseError(f"Отсутствует обязательное поле в ответе: {e}") from e
    except IndexError as e:
        raise LLMResponseParseError("Ответ не содержит элементов в 'choices'") from e

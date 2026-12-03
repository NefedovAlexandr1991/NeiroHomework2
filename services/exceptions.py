class LLMError(Exception):
    """Базовое исключение для ошибок LLM."""
    pass


class LLMTokenError(LLMError):
    """Ошибка получения/использования токена."""
    pass


class LLMServiceError(LLMError):
    """Ошибка сервиса (4xx коды ответа модели)."""
    pass


class LLMExternalServiceError(LLMError):
    """Ошибка внешнего сервиса (5xx коды ответа модели)."""
    pass


class LLMResponseParseError(LLMError):
    """Ошибка парсинга ответа модели."""
    pass

class LLMRateLimitError(LLMError):
    """Ошибка ограничения скорости."""
    pass
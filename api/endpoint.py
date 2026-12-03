from fastapi import FastAPI, HTTPException
from llm.llm import get_token, ask
from services.exceptions import LLMServiceError, LLMExternalServiceError, LLMRateLimitError, LLMResponseParseError
from services.answer_service import parse_response
from pydantic import BaseModel, Field, constr, conint
import logging

logging.basicConfig(level=logging.DEBUG, filename='app.log', filemode='a', encoding='utf-8')
app = FastAPI()

class Prompt(BaseModel):
    """Модель для создания новой задачи."""
    text: str = Field(
        min_length=3,           # Минимальная длина строки
        max_length=1000,         # Максимальная длина строки
        description="Промпт к модели",  # Описание для документации
        examples=["Какая погода в Москве?"]  # Пример значения
    )

@app.post("/")
async def ans(prompt: Prompt):
    try:
        response = ask(prompt.text)
    except LLMServiceError as e:
        logging.error(f'Ошибка backend, обратитесь к администратору: {e}')
        raise HTTPException(status_code=503, detail=str(e))
    except LLMExternalServiceError as e:
        logging.error(f'Ошибка провайдера LLM: {e}')
        raise HTTPException(status_code=502, detail=str(e))
    except LLMRateLimitError as e:
        logging.error(f'Превышен лимит запросов: {e}')
        raise HTTPException(status_code=429, detail=str(e))

    try:
        content = parse_response(response)
    except LLMResponseParseError as e:
        logging.error(f'Ошибка парсинга ответа: {e}')
        raise HTTPException(status_code=504, detail=str(e))
    logging.info(f'Промпт отправлен {prompt.text}. Ответ получен {content}')
    return {"message": content}
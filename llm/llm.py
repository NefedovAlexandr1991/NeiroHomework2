from gigachat import GigaChat
import os
import uuid
import time
import requests
import json
from requests.exceptions import RequestException, HTTPError, Timeout, ConnectionError
from services.exceptions import LLMTokenError, LLMServiceError, LLMExternalServiceError, LLMRateLimitError
from cache.cache import ttl_cache
from dotenv import load_dotenv


url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
load_dotenv()
key = os.getenv('key')


CERT = "C:/Users/nefed/IdeaProjects/NeiroHomework2/llm/russian_cert.pem"
session = requests.Session()
session.verify = CERT



with open('configs/llms_configs.json', 'r', encoding='utf-8') as f:
    llm_config = json.load(f)


def retry_with_fallback(func):
    """Декоратор с retry для Timeout/ConnectionError и остановкой при других ошибках."""
    def wrapper(*args, **kwargs):
        max_retries = 3
        backoff = 1
        last_error = None

        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except (Timeout, ConnectionError) as e:
                last_error = e
                if attempt < max_retries - 1:
                    time.sleep(backoff)
                    backoff *= 2
                continue
            except HTTPError as http_err:
                if http_err.response is not None and http_err.response.status_code == 401:
                    raise LLMTokenError("Ошибка авторизации: неверный ключ") from http_err
                http_err.response.raise_for_status()
                raise
            except Exception as e:
                raise RuntimeError(f"Ошибка получения токена: {e}") from e

        raise RuntimeError(f"Ошибка подключения после {max_retries} попыток: {last_error}") from last_error
    return wrapper


def retry_external_service(func):
    """Декоратор с retry для LLMExternalServiceError (500)."""
    def wrapper(*args, **kwargs):
        max_retries = 3
        backoff = 1
        last_error = None

        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except LLMExternalServiceError as e:
                last_error = e
                if attempt < max_retries - 1:
                    time.sleep(backoff)
                    backoff *= 2
                continue

        raise last_error
    return wrapper


@retry_with_fallback
def get_token(url, key):
    payload = 'scope=GIGACHAT_API_PERS'
    headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Accept': 'application/json',
        "RqUID": str(uuid.uuid4()),
        "Authorization": f"Basic {key}"
    }
    response = requests.request("POST", url, headers=headers, data=payload, timeout=10)
    response.raise_for_status()
    token = json.loads(response.text)
    return token["access_token"], '200', 'OK'


@retry_external_service
@ttl_cache(ttl_seconds=600)
def ask(prompt):
    token, status, msg = get_token(url, key)
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    body = {
        "model": llm_config["model_name"],
        "messages": [
            {"role": "system", "content": llm_config["system_prompt"]},
            {"role": "user", "content": prompt},
        ],
        "temperature": llm_config["temperature"],
    }
    r = requests.post(llm_config["api_url"], headers=headers, json=body, timeout=60)
    if r.status_code == 200:
        return r
    elif r.status_code == 429:
        raise LLMRateLimitError("Слишком много запросов в секунду. Подождите 10 секунд перед повторной попыткой.")
    elif 400 <= r.status_code < 500:
        raise LLMServiceError(f"Внутренняя ошибка сервиса, обратитесь к администратору: {r.status_code}")
    elif 500 <= r.status_code < 600:
        raise LLMExternalServiceError(f"Ошибка LLM провайдера: {r.status_code}")
    return r
from jobby.config import settings
from ollama import chat
import json
import requests

def generate(prompt: str) -> str:
    provider = settings.llm_provider
    if provider == "ollama":
        return _generate_with_ollama(prompt)
    elif provider == "openrouter":
        return _generate_with_openrouter(prompt)
    else:
        raise AttributeError(
            f"Unknown provider: {provider}\n Please choose either ollama or openrouter")

def _generate_with_ollama(prompt: str) -> str:
    model = settings.llm_model

    response = chat(
        model=model,
        messages=[{"role": 'user', "content": prompt}],
        think=False,
        options = {'temperature': 0},
    )
    return response.message.content

def _generate_with_openrouter(prompt: str) -> str:
    api_key = settings.openrouter_api_key
    model = settings.llm_model

    response = requests.post(
        url="https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        data=json.dumps({
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            "reasoning": {"enabled": False}
        }),
        timeout=settings.llm_timeout,
    )
    response.raise_for_status()
    response = response.json()
    return response['choices'][0]['message']['content']
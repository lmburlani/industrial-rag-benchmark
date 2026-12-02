import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.2"


def generate(prompt, model=MODEL):
    try:
        response = requests.post(
            OLLAMA_URL,
            json={"model": model, "prompt": prompt, "stream": False, "options": {"temperature": 0}},
            timeout=120,
        )
        response.raise_for_status()
    except requests.RequestException as e:
        raise RuntimeError(f"Falha ao chamar o Ollama. Ele está aberto e o modelo '{model}' foi baixado? ({e})") from e
    return response.json()["response"].strip()

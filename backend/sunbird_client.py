import os
import base64
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.sunbird.ai"

def _headers(json=False):
    h = {"Authorization": f"Bearer {os.getenv('SUNBIRD_API_TOKEN')}"}
    if json:
        h["Content-Type"] = "application/json"
    return h

SPEAKER_IDS = {
    "lug": 248,
    "ach": 241,
    "teo": 242,
    "nyn": 243,
    "lgg": 245,
}

def transcribe(audio_path: str, filename: str, language: str = "lug") -> dict:
    """Call STT endpoint."""
    with open(audio_path, "rb") as f:
        resp = requests.post(
            f"{BASE_URL}/tasks/stt",
            headers=_headers(),
            files={"audio": (filename, f)},
            data={"language": language, "adapter": language},
            timeout=180,
        )
    resp.raise_for_status()
    return resp.json()


def sunflower_inference(system_prompt: str, user_text: str) -> str:
    """Call Sunflower LLM and return the content string."""
    resp = requests.post(
        f"{BASE_URL}/tasks/sunflower_inference",
        headers=_headers(json=True),
        json={
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_text},
            ],
            "model_type": "qwen",
            "temperature": 0.3,
        },
        timeout=180,
    )
    resp.raise_for_status()
    return resp.json()["content"]


def synthesise(text: str, language: str = "lug") -> bytes:
    """Call TTS and return raw audio bytes (downloaded immediately)."""
    speaker_id = SPEAKER_IDS.get(language, 248)
    resp = requests.post(
        f"{BASE_URL}/tasks/tts",
        headers=_headers(json=True),
        json={"text": text, "speaker_id": speaker_id, "temperature": 0.7},
        timeout=60,
    )
    resp.raise_for_status()
    audio_url = resp.json()["output"]["audio_url"]

    # Download immediately — signed URL expires in 2 minutes
    audio_resp = requests.get(audio_url, timeout=30)
    audio_resp.raise_for_status()
    return audio_resp.content
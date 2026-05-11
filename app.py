import os
import subprocess
import base64
import tempfile
import requests
import streamlit as st
from dotenv import load_dotenv
from mutagen.mp3 import MP3
from mutagen.wave import WAVE

load_dotenv()

BASE_URL = "https://api.sunbird.ai"
TOKEN = os.getenv("SUNBIRD_API_TOKEN")

LANGUAGES = {
    "Luganda":    "lug",
    "Acholi":     "ach",
    "Ateso":      "teo",
    "Runyankole": "nyn",
    "Lugbara":    "lgg",
}

STT_LANGUAGES = {
    
    "Luganda":    "lug",
    "Acholi":     "ach",
    "Ateso":      "teo",
    "Runyankole": "nyn",
    "Lugbara":    "lgg",
}

SPEAKER_IDS = {
    "lug": 248, "ach": 241,
    "teo": 242, "nyn": 243, "lgg": 245,
}

LANG_NAMES = {
    "lug": "Luganda", "ach": "Acholi",
    "teo": "Ateso",   "nyn": "Runyankole", "lgg": "Lugbara",
}

def auth_headers(json=False):
    h = {"Authorization": f"Bearer {TOKEN}"}
    if json:
        h["Content-Type"] = "application/json"
    return h

def get_duration_minutes(path, suffix):
    try:
        if suffix == ".mp3":
            return MP3(path).info.length / 60
        elif suffix == ".wav":
            return WAVE(path).info.length / 60
    except Exception:
        pass
    return 0.0

def convert_to_wav(input_path, output_path):
    """Convert any audio format to 16kHz mono wav using ffmpeg."""
    subprocess.run([
        "ffmpeg", "-i", input_path,
        "-ar", "16000", "-ac", "1",
        "-c:a", "pcm_s16le",
        output_path, "-y"
    ], check=True, capture_output=True)

def stt(audio_path, filename, language):
    last_error = None
    
    # Try 1: converted wav
    wav_path = audio_path + "_converted.wav"
    try:
        convert_to_wav(audio_path, wav_path)
        with open(wav_path, "rb") as f:
            resp = requests.post(
                f"{BASE_URL}/tasks/stt",
                headers=auth_headers(),
                files={"audio": ("audio.wav", f, "audio/wav")},
                data={"language": language, "adapter": language},
                timeout=300,
            )
        if resp.ok:
            return resp.json()["audio_transcription"]
        last_error = resp.text
    except Exception as e:
        last_error = e
    finally:
        if os.path.exists(wav_path):
            os.unlink(wav_path)

    # Try 2: original file as fallback
    try:
        with open(audio_path, "rb") as f:
            resp = requests.post(
                f"{BASE_URL}/tasks/stt",
                headers=auth_headers(),
                files={"audio": (filename, f)},
                data={"language": language, "adapter": language},
                timeout=300,
            )
        resp.raise_for_status()
        return resp.json()["audio_transcription"]
    except Exception as e:
        raise Exception(f"STT failed on both attempts. Last error: {last_error} / {e}")

def sunflower(system_prompt, user_text):
    resp = requests.post(
        f"{BASE_URL}/tasks/sunflower_inference",
        headers=auth_headers(json=True),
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

def tts(text, language):
    speaker_id = SPEAKER_IDS.get(language, 248)
    last_error = None
    for attempt in range(3):
        try:
            resp = requests.post(
                f"{BASE_URL}/tasks/tts",
                headers=auth_headers(json=True),
                json={"text": text, "speaker_id": speaker_id, "temperature": 0.7},
                timeout=180,
            )
            resp.raise_for_status()
            audio_url = resp.json()["output"]["audio_url"]
            audio_resp = requests.get(audio_url, timeout=60)
            audio_resp.raise_for_status()
            return audio_resp.content
        except Exception as e:
            last_error = e
            continue
    raise last_error

# ── UI ────────────────────────────────────────────────────────────────────────
st.set_page_config(page_title="Sunbird AI Pipeline", page_icon="🌻")
st.title("🌻 Sunbird AI — Summarise & Translate")
st.caption("Powered by Sunbird AI's Sunflower LLM and Speech APIs")

input_mode = st.radio("Input type", ["Text", "Audio file"], horizontal=True)
text_input = ""
audio_file = None
audio_lang_code = "eng"  # default

if input_mode == "Text":
    text_input = st.text_area("Paste or type your text here", height=200)
else:
    audio_file = st.file_uploader(
        "Upload audio (mp3, wav, ogg, m4a, aac — max 5 min)",
        type=["mp3", "wav", "ogg", "m4a", "aac"],
    )
    audio_lang_name = st.selectbox("Language spoken in audio", list(STT_LANGUAGES.keys()))
    audio_lang_code = "lug"  # default

target_lang_name = st.selectbox("Translate summary into", list(LANGUAGES.keys()))
target_lang_code = LANGUAGES[target_lang_name]

if st.button("▶ Run pipeline", type="primary"):
    try:
        source_text = ""

        # Step 1: STT
        if input_mode == "Audio file":
            if not audio_file:
                st.error("Please upload an audio file.")
                st.stop()

            suffix = os.path.splitext(audio_file.name)[1].lower()
            allowed = {".mp3", ".wav", ".ogg", ".m4a", ".aac"}
            if suffix not in allowed:
                st.error(f"Unsupported file type: {suffix}")
                st.stop()

            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(audio_file.getvalue())
                tmp_path = tmp.name

            duration = get_duration_minutes(tmp_path, suffix)
            if duration > 5:
                os.unlink(tmp_path)
                st.error(f"Audio is {duration:.1f} min long. Maximum is 5 minutes.")
                st.stop()

            with st.spinner("Transcribing audio… (may take 1-5 minutes on first request)"):
             source_text = stt(tmp_path, audio_file.name, audio_lang_code)
            os.unlink(tmp_path)

            st.subheader(" Transcript")
            st.write(source_text)
        else:
            if not text_input.strip():
                st.error("Please enter some text.")
                st.stop()
            source_text = text_input

        st.subheader(" Original Text")
        st.write(source_text)

        # Step 2: Summarise
        with st.spinner("Summarising…"):
            summary = sunflower(
                "You are a summarisation assistant. Summarise the following text concisely in English. Return only the summary.",
                source_text,
            )
        st.subheader(" Summary (English)")
        st.write(summary)

        # Step 3: Translate
        with st.spinner(f"Translating to {target_lang_name}…"):
            translated = sunflower(
                f"Translate the following English text into {LANG_NAMES[target_lang_code]}. Return only the translated text.",
                summary,
            )
        st.subheader(f" Translated Summary ({target_lang_name})")
        st.write(translated)

        # Step 4: TTS
        with st.spinner("Generating audio… (this can take up to 3 minutes, please wait)"):
            audio_bytes = tts(translated, target_lang_code)

        st.subheader(" Generated Audio")
        st.audio(audio_bytes, format="audio/mp3")
        st.download_button("⬇ Download audio", audio_bytes, "summary.mp3", "audio/mp3")

    except requests.HTTPError as e:
        st.error(f"❌ API error: {e.response.json().get('detail', str(e))}")
    except Exception as e:
        st.error(f"❌ Error: {str(e)}")
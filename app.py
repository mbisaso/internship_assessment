import base64
import requests
import streamlit as st

BACKEND = "http://localhost:5000"

LANGUAGES = {
    "Luganda":    "lug",
    "Acholi":     "ach",
    "Ateso":      "teo",
    "Runyankole": "nyn",
    "Lugbara":    "lgg",
}

st.set_page_config(page_title="Sunbird AI Pipeline", page_icon="🌻")
st.title("🌻 Sunbird AI — Summarise & Translate")
st.caption("Powered by Sunbird AI's Sunflower LLM and Speech APIs")

# ── Input switching (Bullet 1) ────────────────────────────────────────────────
input_mode = st.radio("Input type", ["Text", "Audio file"], horizontal=True)

text_input = ""
audio_file = None

if input_mode == "Text":
    text_input = st.text_area("Paste or type your text here", height=200)
else:
    audio_file = st.file_uploader(
        "Upload audio (mp3, wav, ogg, m4a, aac — max 5 min)",
        type=["mp3", "wav", "ogg", "m4a", "aac"],
    )

# ── Language picker (Bullet 3) ────────────────────────────────────────────────
target_lang_name = st.selectbox("Translate summary into", list(LANGUAGES.keys()))
target_lang_code = LANGUAGES[target_lang_name]

# ── Run pipeline ──────────────────────────────────────────────────────────────
if st.button("▶ Run pipeline", type="primary"):

    if input_mode == "Audio file":
        if not audio_file:
            st.error("Please upload an audio file.")
            st.stop()

        with st.spinner("Running full pipeline… (this may take a minute)"):
            resp = requests.post(
                f"{BACKEND}/run",
                data={"input_mode": "audio", "target_language": target_lang_code},
                files={"audio": (audio_file.name, audio_file.getvalue())},
                timeout=300,
            )
    else:
        if not text_input.strip():
            st.error("Please enter some text.")
            st.stop()

        with st.spinner("Running full pipeline… (this may take a minute)"):
            resp = requests.post(
                f"{BACKEND}/run",
                data={
                    "input_mode": "text",
                    "text": text_input,
                    "target_language": target_lang_code,
                },
                timeout=400,
            )

    data = resp.json()

    # Bullet 5: surface API errors clearly
    if not resp.ok:
        st.error(f"❌ Error: {data.get('error', 'Unknown error')}")
        st.stop()

    # Bullet 4: show all intermediate results
    if "transcript" in data:
        st.subheader(" Transcript")
        st.write(data["transcript"])

    st.subheader(" Original Text")
    st.write(data["original_text"])

    st.subheader(" Summary (English)")
    st.write(data["summary"])

    st.subheader(f"Translated Summary ({target_lang_name})")
    st.write(data["translated_text"])

    st.subheader("Generated Audio")
    audio_bytes = base64.b64decode(data["audio_b64"])
    st.audio(audio_bytes, format="audio/mp3")
    st.download_button("⬇ Download audio", audio_bytes, "summary.mp3", "audio/mp3")
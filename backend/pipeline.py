from backend.sunbird_client import transcribe, sunflower_inference, synthesise

LANG_NAMES = {
    "lug": "Luganda",
    "ach": "Acholi",
    "teo": "Ateso",
    "nyn": "Runyankole",
    "lgg": "Lugbara",
}

def run_pipeline(
    text: str = None,
    audio_path: str = None,
    audio_filename: str = None,
    audio_language: str = "lug",
    target_language: str = "lug",
) -> dict:
    """
    Full pipeline: (audio → transcript) → summary → translation → audio.
    Returns a dict with all intermediate results.
    """
    result = {}

    # Step 1: Transcribe if audio provided
    if audio_path:
        stt_response = transcribe(audio_path, audio_filename, audio_language)
        transcript = stt_response["audio_transcription"]
        result["transcript"] = transcript
        text = transcript

    if not text:
        raise ValueError("No text to process.")

    result["original_text"] = text

    # Step 2: Summarise
    summary = sunflower_inference(
        system_prompt=(
            "You are a helpful summarisation assistant. "
            "Summarise the following text concisely in English. "
            "Return only the summary, nothing else."
        ),
        user_text=text,
    )
    result["summary"] = summary

    # Step 3: Translate
    lang_name = LANG_NAMES.get(target_language, target_language)
    translated = sunflower_inference(
        system_prompt=(
            f"You are a translation assistant. Translate the following English text "
            f"into {lang_name}. Return only the translated text, nothing else."
        ),
        user_text=summary,
    )
    result["translated_text"] = translated

    # Step 4: Synthesise speech
    audio_bytes = synthesise(translated, target_language)
    result["audio_bytes"] = audio_bytes

    return result
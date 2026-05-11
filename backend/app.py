import os
import base64
import tempfile
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from mutagen.mp3 import MP3
from mutagen.wave import WAVE
from backend.pipeline import run_pipeline

load_dotenv()

app = Flask(__name__)
CORS(app)


def get_audio_duration_minutes(path, suffix):
    try:
        if suffix == ".mp3":
            return MP3(path).info.length / 60
        elif suffix == ".wav":
            return WAVE(path).info.length / 60
    except Exception:
        pass
    return 0.0


@app.route("/run", methods=["POST"])
def run():
    target_language = request.form.get("target_language", "lug")
    input_mode = request.form.get("input_mode", "text")

    try:
        if input_mode == "audio":
            # ── Audio path ────────────────────────────────────────────────
            if "audio" not in request.files:
                return jsonify({"error": "No audio file provided"}), 400

            audio_file = request.files["audio"]
            filename = audio_file.filename or "upload"
            suffix = os.path.splitext(filename)[1].lower()
            allowed = {".mp3", ".wav", ".ogg", ".m4a", ".aac"}

            if suffix not in allowed:
                return jsonify({"error": f"Unsupported file type '{suffix}'. Use mp3, wav, ogg, m4a or aac."}), 400

            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                audio_file.save(tmp.name)
                tmp_path = tmp.name

            # Bullet 2: reject audio longer than 5 minutes
            duration = get_audio_duration_minutes(tmp_path, suffix)
            if duration > 5:
                os.unlink(tmp_path)
                return jsonify({
                    "error": f"Audio is {duration:.1f} minutes long. Maximum allowed is 5 minutes."
                }), 400

            try:
                result = run_pipeline(
                    audio_path=tmp_path,
                    audio_filename=filename,
                    audio_language=target_language,
                    target_language=target_language,
                )
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)

        else:
            # ── Text path ─────────────────────────────────────────────────
            text = request.form.get("text", "").strip()
            if not text:
                return jsonify({"error": "No text provided"}), 400

            result = run_pipeline(text=text, target_language=target_language)

        # Encode audio bytes to base64 for JSON transport
        audio_b64 = base64.b64encode(result.pop("audio_bytes")).decode()
        result["audio_b64"] = audio_b64
        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
---
title: Sunbird AI Web App
emoji: 🌻
colorFrom: yellow
colorTo: green
sdk: streamlit
sdk_version: "1.57.0"
app_file: app.py
pinned: false
---

# Sunbird AI — Summarise & Translate
Powered by Sunbird AI's Sunflower LLM and Speech APIs.

 # Project Description
A Generative AI web application powered by Sunbird AI's Sunflower LLM and Speech APIs. Users can provide either typed text or an uploaded audio file. The app transcribes the audio if provided, summarises the content in English, translates the summary into a chosen Ugandan local language (Luganda, Acholi, Ateso, Runyankole, or Lugbara), and generates a playable audio clip of the translated summary, displaying all intermediate results along the way.

# Architecture Overview
Input (text or audio file)
│
▼
[STT, Transcribe audio to text]
POST https://api.sunbird.ai/tasks/stt
Converts uploaded audio into written text (Ugandan languages only)
│
▼
[Summarise,Generate English summary]
POST https://api.sunbird.ai/tasks/sunflower_inference
Sunflower LLM condenses the text into a short English summary
│
▼
[Translate, Convert summary to local language]
POST https://api.sunbird.ai/tasks/sunflower_inference
Sunflower LLM translates the English summary into the chosen language
│
▼
[TTS, Generate audio from translated text]
POST https://api.sunbird.ai/tasks/tts
Sunbird TTS converts the translated summary into a playable mp3
│
▼
Output: transcript + original text + English summary + translated summary + audio player

# Local setup
## 1. Clone the repository
Open your terminal (PowerShell, or VS Code terminal) and run:
git clone <your-repo-url>
cd sunbird-app

## 2. Create and activate a virtual environment 
# Windows
python -m venv venv
then activate it
.\venv\Scripts\Activate.ps1

# Mac/Linux
python -m venv venv
source venv/bin/activate

## 3. Install dependencies
pip install -r requirements.txt

## 4. Configure environment variables
# Copy the example file
 **Windows:** `copy .env.example .env`
 **Mac/Linux:** `cp .env.example .env`

Open `.env` and replace `your_token_here` with your real Sunbird API token.
Get your token at: https://api.sunbird.ai/tokens

## 5. Run the app

streamlit run app.py

App opens at: http://localhost:8501


# Environment Variables

| Variable | Description |

| `SUNBIRD_API_TOKEN` | Your Sunbird AI API token — obtain from https://api.sunbird.ai/tokens. Required for all API calls (STT, Summarise, Translate, TTS). |

# Usage

## Text Input
![Text input example](screenshots/text-input.png)

### Results
![Pipeline results](screenshots/results.png)


# Deployed Link
 https://huggingface.co/spaces/marvin99xx/sunbird-AI_web-app

# Known Limitations
- Audio files must be under 5 minutes , longer files are rejected with a clear error message
- STT only supports Ugandan languages: Luganda, Acholi, Ateso, Runyankole, Lugbara ,English audio is not supported
- STT works best with clear, noise-free recordings of a single speaker
- Synthesized audio (TTS output) cannot be re-used as STT input
- The Sunbird API occasionally times out due to cold starts on the free tier. If a request fails, simply try again, it usually works on the second attempt
- TTS signed audio URLs expire within 2 minutes but the audio is downloaded on the server-side immediately to prevent this
- No support for batch processing or concurrent requests
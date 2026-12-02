# AI-Powered Interview Simulator

## Setup
1. Open this folder in VS Code.
2. In the terminal run: `pip install -r requirements.txt`
3. Create `.streamlit/secrets.toml` (copy `secrets.toml.example`) and add your Groq API key:
   `GROQ_API_KEY = "your_key_here"`
4. Run: `streamlit run app.py`

## Features
- Home page and navigation
- Select role, difficulty and topic
- Generate an interview question using Groq
- Submit text or microphone-recorded answers
- Transcribe voice with Groq Whisper
- AI score, feedback, missing points and improved answer
- Performance report and CSV export

## Important
- Never share your API key or upload `secrets.toml` publicly.
- Interview history is stored only in Streamlit session memory and resets when the session ends.
- If the Groq model name is unavailable for your account, update `model="openai/gpt-oss-20b"` in `app.py` to a model currently available in your Groq Console.

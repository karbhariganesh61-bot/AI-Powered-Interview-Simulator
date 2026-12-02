import streamlit as st
import pandas as pd
from groq import Groq
import json
import re
from datetime import datetime

st.set_page_config(
    page_title="AI Interview Simulator",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------- SESSION STATE ----------
defaults = {
    "history": [],
    "question": "",
    "role": "Data Analyst",
    "difficulty": "Beginner",
    "question_number": 0,
    "last_feedback": None,
    "last_answer": ""
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ---------- API CONNECTION ----------
def get_client():
    api_key = st.secrets.get("GROQ_API_KEY", "")
    if not api_key or api_key == "PASTE_YOUR_NEW_GROQ_API_KEY_HERE":
        return None
    return Groq(api_key=api_key)

def ask_groq(messages, json_mode=False):
    client = get_client()
    if client is None:
        raise ValueError(
            "Groq API key not found. Add GROQ_API_KEY in "
            ".streamlit/secrets.toml and restart Streamlit."
        )
    kwargs = {
        "model": "openai/gpt-oss-20b",
        "messages": messages,
        "temperature": 0.5
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    result = client.chat.completions.create(**kwargs)
    return result.choices[0].message.content

def clean_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return json.loads(text)

def generate_question(role, difficulty, topic):
    prompt = f"""
Create ONE realistic interview question.
Job role: {role}
Difficulty: {difficulty}
Topic preference: {topic if topic else "Any relevant topic for this role"}
Return only the question, with no introduction or numbering.
"""
    return ask_groq([
        {"role": "system", "content": "You are an experienced technical interviewer."},
        {"role": "user", "content": prompt}
    ]).strip()

def evaluate_answer(role, difficulty, question, answer):
    prompt = f"""
Evaluate this candidate's interview answer fairly.

Role: {role}
Difficulty: {difficulty}
Question: {question}
Candidate answer: {answer}

Return a JSON object with exactly these keys:
score: integer from 0 to 10
accuracy: concise assessment of technical correctness
communication: concise assessment of clarity
missing_points: important points missing, or "No major points missing"
improved_answer: a clear, correct sample answer suitable for an interview
suggestions: 2 or 3 practical improvement suggestions

Be constructive. Do not give a high score to an incorrect or empty answer.
"""
    raw = ask_groq([
        {"role": "system", "content": "You are a fair and helpful technical interview evaluator. Return valid JSON only."},
        {"role": "user", "content": prompt}
    ], json_mode=True)
    data = clean_json(raw)
    data["score"] = max(0, min(10, int(data.get("score", 0))))
    return data

# ---------- SIDEBAR ----------
st.sidebar.title("🎯 Interview Coach")
page = st.sidebar.radio(
    "Navigation",
    ["Home", "Practice Interview", "Performance Report"]
)
st.sidebar.divider()
st.sidebar.caption("AI-powered mock interview practice")

# ---------- HOME ----------
if page == "Home":
    st.title("🎯 AI-Powered Interview Simulator")
    st.write("Practise job interviews with AI-generated questions and instant feedback.")
    col1, col2, col3 = st.columns(3)
    col1.metric("Interviews completed", len(st.session_state.history))
    avg = (
        sum(item["score"] for item in st.session_state.history) / len(st.session_state.history)
        if st.session_state.history else 0
    )
    col2.metric("Average score", f"{avg:.1f}/10")
    col3.metric("Available roles", "5+")

    st.subheader("How it works")
    steps = [
        ("1. Select role and difficulty", "Choose the job role and your interview level."),
        ("2. Generate a question", "The AI interviewer creates a relevant question."),
        ("3. Answer by text or voice", "Type your answer or record it; voice is transcribed into text."),
        ("4. Get instant feedback", "Receive a score, evaluation, missing points and an improved answer.")
    ]
    for title, desc in steps:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(desc)

    st.info("Start from **Practice Interview** in the left navigation.")
    st.caption("Note: Your interview history is kept in the current Streamlit session. It is not permanent storage.")

# ---------- PRACTICE ----------
elif page == "Practice Interview":
    st.title("📝 Practice Interview")
    st.write("Choose your interview settings and start practising.")

    roles = [
        "Data Analyst", "Data Scientist", "Python Developer",
        "SQL Developer", "Business Analyst"
    ]
    difficulties = ["Beginner", "Intermediate", "Advanced"]
    topics = {
        "Data Analyst": ["Any", "Excel", "SQL", "Python", "Pandas", "Power BI", "Statistics"],
        "Data Scientist": ["Any", "Python", "Pandas", "NumPy", "Machine Learning", "Statistics"],
        "Python Developer": ["Any", "Python Basics", "OOP", "Data Structures", "Libraries"],
        "SQL Developer": ["Any", "SQL Basics", "Joins", "Subqueries", "Window Functions"],
        "Business Analyst": ["Any", "Requirements", "Excel", "KPIs", "Business Case"]
    }

    c1, c2, c3 = st.columns(3)
    with c1:
        role = st.selectbox("Select job role", roles, index=roles.index(st.session_state.role))
    with c2:
        difficulty = st.selectbox("Select difficulty", difficulties, index=difficulties.index(st.session_state.difficulty))
    with c3:
        topic = st.selectbox("Choose topic", topics[role])

    st.session_state.role = role
    st.session_state.difficulty = difficulty

    if st.button("✨ Generate Interview Question", type="primary", use_container_width=True):
        try:
            with st.spinner("Generating your interview question..."):
                st.session_state.question = generate_question(
                    role, difficulty, "" if topic == "Any" else topic
                )
                st.session_state.question_number += 1
                st.session_state.last_feedback = None
                st.session_state.last_answer = ""
        except Exception as e:
            st.error(f"Could not generate a question: {e}")

    if st.session_state.question:
        st.subheader(f"Question {st.session_state.question_number}")
        st.info(st.session_state.question)

        st.markdown("### Submit your answer")
        typed_answer = st.text_area(
            "Type your answer here",
            height=160,
            placeholder="Write your answer in your own words..."
        )
        audio_file = st.audio_input("Or record your answer using your microphone")

        if st.button("📤 Submit Answer & Get Feedback", type="primary", use_container_width=True):
            final_answer = typed_answer.strip()

            if audio_file is not None:
                try:
                    with st.spinner("Transcribing your voice..."):
                        client = get_client()
                        if client is None:
                            raise ValueError("Add your Groq API key in .streamlit/secrets.toml first.")
                        transcription = client.audio.transcriptions.create(
                            model="whisper-large-v3-turbo",
                            file=("candidate_answer.wav", audio_file.getvalue()),
                            response_format="text"
                        )
                        voice_text = transcription if isinstance(transcription, str) else getattr(transcription, "text", str(transcription))
                        if final_answer:
                            final_answer += "\n\nVoice answer transcription:\n" + voice_text
                        else:
                            final_answer = voice_text.strip()
                except Exception as e:
                    st.error(f"Voice transcription failed: {e}")

            if not final_answer:
                st.warning("Please type an answer or record your voice before submitting.")
            else:
                try:
                    with st.spinner("AI is evaluating your answer..."):
                        feedback = evaluate_answer(
                            role, difficulty, st.session_state.question, final_answer
                        )
                    st.session_state.last_feedback = feedback
                    st.session_state.last_answer = final_answer
                    st.session_state.history.append({
                        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "role": role,
                        "difficulty": difficulty,
                        "question": st.session_state.question,
                        "answer": final_answer,
                        "score": feedback["score"],
                        "accuracy": feedback.get("accuracy", ""),
                        "communication": feedback.get("communication", ""),
                        "missing_points": feedback.get("missing_points", ""),
                        "improved_answer": feedback.get("improved_answer", ""),
                        "suggestions": feedback.get("suggestions", "")
                    })
                except Exception as e:
                    st.error(f"Could not evaluate the answer: {e}")

        if st.session_state.last_feedback:
            feedback = st.session_state.last_feedback
            st.divider()
            st.subheader("📊 AI Feedback")
            st.metric("Your score", f'{feedback["score"]}/10')
            st.progress(feedback["score"] / 10)
            a, b = st.columns(2)
            with a:
                st.markdown("**Answer accuracy**")
                st.write(feedback.get("accuracy", "Not provided"))
            with b:
                st.markdown("**Communication**")
                st.write(feedback.get("communication", "Not provided"))
            st.markdown("**Missing points**")
            st.write(feedback.get("missing_points", "Not provided"))
            st.markdown("**Improved sample answer**")
            st.success(feedback.get("improved_answer", "Not provided"))
            st.markdown("**Suggestions to improve**")
            st.write(feedback.get("suggestions", "Not provided"))

            if st.button("➡️ Next Question"):
                st.session_state.question = ""
                st.session_state.last_feedback = None
                st.session_state.last_answer = ""
                st.rerun()

# ---------- PERFORMANCE ----------
elif page == "Performance Report":
    st.title("📈 Performance Report")
    if not st.session_state.history:
        st.info("No interview attempts yet. Complete an interview to see your report.")
    else:
        df = pd.DataFrame(st.session_state.history)
        average = df["score"].mean()
        best = df["score"].max()
        x, y, z = st.columns(3)
        x.metric("Questions answered", len(df))
        y.metric("Average score", f"{average:.2f}/10")
        z.metric("Best score", f"{best}/10")

        st.subheader("Score by question")
        chart_df = df[["question", "score"]].copy()
        chart_df["Question"] = chart_df["question"].str.slice(0, 55)
        st.bar_chart(chart_df.set_index("Question")["score"])

        st.subheader("Interview history")
        st.dataframe(
            df[["date", "role", "difficulty", "question", "score"]],
            use_container_width=True,
            hide_index=True
        )
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Download full interview report (CSV)",
            data=csv,
            file_name="interview_performance_report.csv",
            mime="text/csv"
        )
        if st.button("Clear session history"):
            st.session_state.history = []
            st.rerun()

st.sidebar.divider()
st.sidebar.caption("Built with Python • Streamlit • Groq • Whisper • Pandas")

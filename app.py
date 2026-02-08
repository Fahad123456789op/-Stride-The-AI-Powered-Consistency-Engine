import streamlit as st
import google.generativeai as genai
import pandas as pd
import sqlite3
import json
import time
from datetime import datetime, timedelta
from PIL import Image

# --- 1. PRO CONFIGURATION ---
st.set_page_config(
    page_title="Stride Pro",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# !!! PASTE YOUR API KEY BELOW !!!
API_KEY = "AIzaSyBTdP1scUSpfJHW3PiJtaHV8r5QnuPiaB8"

# --- 2. SETUP & STYLING ---
try:
    genai.configure(api_key=API_KEY)
    # Using gemini-1.5-flash for speed and reliability
    model = genai.GenerativeModel('gemini-2.5-flash')
except Exception as e:
    st.error(f"⚠️ API Key Error: {e}")

# Professional CSS
st.markdown("""
<style>
    .block-container {padding-top: 2rem; padding-bottom: 2rem;}
    .stButton button {width: 100%; border-radius: 8px; font-weight: 600;}
    .stMetric {background-color: #ffffff; padding: 15px; border-radius: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); border: 1px solid #eee;}
    [data-testid="stSidebar"] {background-color: #f8f9fa;}
    h1, h2, h3 {font-family: 'Helvetica', sans-serif;}
</style>
""", unsafe_allow_html=True)

# --- 3. DATABASE ENGINE ---
def init_db():
    conn = sqlite3.connect('stride.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY)''')
    c.execute('''CREATE TABLE IF NOT EXISTS daily_logs 
                 (id INTEGER PRIMARY KEY, username TEXT, date TEXT, task TEXT, category TEXT, details TEXT, status TEXT)''')
    conn.commit()
    conn.close()

def add_log(username, task, category, details, status="Completed"):
    conn = sqlite3.connect('stride.db')
    c = conn.cursor()
    c.execute("INSERT INTO daily_logs (username, date, task, category, details, status) VALUES (DATE('now'), ?, ?, ?, ?, ?)", 
              (username, task, category, details, status))
    conn.commit()
    conn.close()

def get_logs(username):
    conn = sqlite3.connect('stride.db')
    df = pd.read_sql_query("SELECT * FROM daily_logs WHERE username = ? ORDER BY id DESC", conn, params=(username,))
    conn.close()
    return df

# --- 4. ANALYTICS ENGINE ---
def calculate_streak(df):
    if df.empty: return 0
    dates = pd.to_datetime(df['date']).dt.date.unique()
    dates = sorted(dates, reverse=True)
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)
    if dates[0] != today and dates[0] != yesterday: return 0
    streak = 1
    for i in range(len(dates) - 1):
        if dates[i] - dates[i+1] == timedelta(days=1): streak += 1
        else: break
    return streak

# --- 5. AI ENGINE ---
def get_ai_response(prompt):
    try:
        response = model.generate_content(prompt)
        text = response.text.replace("```json", "").replace("```", "").strip()
        return json.loads(text)
    except Exception as e:
        return None

# --- 6. SESSION STATE ---
if 'user' not in st.session_state: st.session_state['user'] = None
if 'xp' not in st.session_state: st.session_state['xp'] = 0
if 'gen_workout' not in st.session_state: st.session_state['gen_workout'] = None
if 'gen_study' not in st.session_state: st.session_state['gen_study'] = None
if 'gen_project' not in st.session_state: st.session_state['gen_project'] = None

init_db()

# --- 7. AUTHENTICATION ---
if st.session_state['user'] is None:
    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        st.title("⚡ Stride")
        st.write("### The Consistency Engine")
        with st.form("login_form"):
            username = st.text_input("Username", placeholder="Enter your name")
            submitted = st.form_submit_button("Launch Workspace 🚀")
            if submitted and username:
                st.session_state['user'] = username
                st.rerun()

# --- 8. MAIN APPLICATION ---
else:
    df_logs = get_logs(st.session_state['user'])
    streak = calculate_streak(df_logs)
    
    with st.sidebar:
        st.markdown(f"## 👋 Hi, {st.session_state['user']}")
        level = (st.session_state['xp'] // 100) + 1
        xp_mod = st.session_state['xp'] % 100
        st.caption(f"**Level {level}** • {st.session_state['xp']} Total XP")
        st.progress(xp_mod / 100)
        st.divider()
        menu = st.radio("Navigation", ["Dashboard", "Analytics Hub", "Activity Log"], label_visibility="collapsed")
        st.divider()
        if st.button("Log Out"):
            st.session_state['user'] = None
            st.rerun()

    if menu == "Dashboard":
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("🔥 Streak", f"{streak} Days")
        c2.metric("⚡ Total XP", st.session_state['xp'])
        c3.metric("✅ Tasks Done", len(df_logs))
        c4.metric("🏆 Top Focus", df_logs['category'].mode()[0] if not df_logs.empty else "None")
        
        st.divider()
        st.subheader("Today's Actions")
        tab_fit, tab_study, tab_skill, tab_content = st.tabs(["💪 Fitness", "🎓 Study", "🛠 Projects", "🎬 Content"])
        
        # --- TAB 1: FITNESS ---
        with tab_fit:
            c1, c2 = st.columns([1.2, 1])
            with c1:
                st.info("🏋️‍♂️ **Workout Generator**")
                with st.form("workout_form"):
                    col_a, col_b = st.columns(2)
                    with col_a: muscle = st.selectbox("Focus Area", ["Chest", "Back", "Legs", "Arms", "Cardio"])
                    with col_b: diff = st.select_slider("Intensity", ["Beginner", "Intermediate", "Advanced"])
                    if st.form_submit_button("Generate Plan"):
                        with st.status("🤖 Consulting Coach Gemini...", expanded=True) as status:
                            prompt = f"Create a {diff} gym workout for {muscle}. Return JSON: {{'name': 'Title', 'exercises': [{{'name': 'Ex1', 'sets': '3x12'}}]}}"
                            st.session_state['gen_workout'] = get_ai_response(prompt)
                            status.update(label="Plan Ready!", state="complete", expanded=False)

                if st.session_state['gen_workout']:
                    plan = st.session_state['gen_workout']
                    st.write(f"**{plan.get('name')}**")
                    for ex in plan.get('exercises', []):
                        if st.button(f"Log {ex['name']} ({ex['sets']})", key=ex['name']):
                            add_log(st.session_state['user'], ex['name'], "Fitness", ex['sets'])
                            st.session_state['xp'] += 10
                            st.toast(f"Logged {ex['name']}!")
                            time.sleep(1)
                            st.rerun()

            with c2:
                st.success("🥗 **Smart Diet & Vision**")
                img_file = st.file_uploader("Scan Meal", type=['jpg','png'])
                if img_file:
                    image = Image.open(img_file)
                    st.image(image, width=150)
                    if st.button("Analyze & Log"):
                        with st.spinner("Scanning..."):
                            try:
                                res = model.generate_content(["Analyze food. Short summary.", image]).text
                                add_log(st.session_state['user'], "Vision Log", "Diet", res)
                                st.session_state['xp'] += 15
                                st.rerun()
                            except: st.error("Error")

        # --- TAB 2: STUDY (UPDATED WITH VIDEOS) ---
        with tab_study:
            st.info("🧠 **AI Tutor Breakdown**")
            with st.form("study_form"):
                subject = st.text_input("Exam Subject", placeholder="e.g. Data Structures")
                if st.form_submit_button("Break It Down"):
                    with st.status("📚 Finding resources...", expanded=True) as status:
                        # UPDATED PROMPT: Requesting 'video_link'
                        prompt = f"""
                        Break down '{subject}' into 3 exam topics.
                        For each topic, provide a relevant YouTube search URL.
                        Return JSON: 
                        {{
                            "topics": [
                                {{"name": "Topic 1", "time": "30m", "video_link": "https://www.youtube.com/results?search_query=topic+1"}}
                            ]
                        }}
                        """
                        st.session_state['gen_study'] = get_ai_response(prompt)
                        status.update(label="Ready!", state="complete", expanded=False)

            if st.session_state['gen_study']:
                plan = st.session_state['gen_study']
                for topic in plan.get('topics', []):
                    col_txt, col_btn = st.columns([3, 1])
                    with col_txt:
                        st.markdown(f"📖 **{topic['name']}** ({topic['time']})")
                        # Displaying the video link
                        if 'video_link' in topic:
                            st.markdown(f"[📺 Watch Tutorial]({topic['video_link']})")
                    with col_btn:
                        if st.button(f"Finish", key=topic['name']):
                            add_log(st.session_state['user'], topic['name'], "Study", topic['time'])
                            st.session_state['xp'] += 20
                            st.rerun()

        # --- TAB 3: SKILLS ---
        with tab_skill:
            st.warning("💻 **Project Generator**")
            with st.form("skill_form"):
                skill = st.text_input("Skill", placeholder="e.g. Python")
                if st.form_submit_button("Get Challenge"):
                    with st.status("💡 Brainstorming...", expanded=True) as status:
                        prompt = f"Suggest 1 mini-project for {skill}. Return JSON: {{'title': 'Name', 'desc': 'Description', 'stack': 'Tools'}}"
                        st.session_state['gen_project'] = get_ai_response(prompt)
                        status.update(label="Ready!", state="complete", expanded=False)

            if st.session_state['gen_project']:
                proj = st.session_state['gen_project']
                st.write(f"**{proj.get('title')}**")
                st.caption(proj.get('desc'))
                if st.button("Start Project"):
                    add_log(st.session_state['user'], proj['title'], "Skill", "Project Started")
                    st.session_state['xp'] += 50
                    st.rerun()

        # --- TAB 4: CONTENT ---
        with tab_content:
            st.error("🎬 **Creator Studio**")
            video_title = st.text_input("Video Title")
            if st.button("Log Filming 🎥"):
                add_log(st.session_state['user'], video_title, "Content", "Filming")
                st.session_state['xp'] += 30
                st.rerun()

    elif menu == "Analytics Hub":
        st.title("📊 Progress & Trends")
        if not df_logs.empty:
            st.subheader("Weekly Consistency")
            df_logs['date'] = pd.to_datetime(df_logs['date'])
            daily_counts = df_logs.groupby('date').size()
            st.bar_chart(daily_counts)
            st.subheader("Focus Areas")
            cat_counts = df_logs['category'].value_counts()
            st.bar_chart(cat_counts, horizontal=True)
        else:
            st.info("No data yet.")

    elif menu == "Activity Log":
        st.title("📜 History")
        st.dataframe(df_logs, use_container_width=True)
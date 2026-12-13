import streamlit as st
from datetime import datetime, timezone
from database import init_db, save_article, list_saved, save_vocab, list_vocab, save_progress
from news import fetch_news, CATEGORIES
from ai import explain_article, ask_analytical_question, evaluate_answer, extract_vocabulary

st.set_page_config(page_title="World Affairs Intelligence Hub", page_icon="🌍", layout="wide")
init_db()

st.markdown("""
<style>
.block-container {padding-top: 1.6rem; max-width: 1450px;}
.hero {padding: 1.4rem 1.6rem; border-radius: 18px; background: linear-gradient(115deg,#102b45,#1e5470); color:white;}
.hero h1 {color:white; margin-bottom:.25rem;}
.hero p {color:#d8e8f2; margin:0;}
.small-muted {color: #718096; font-size:.88rem;}
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.title("🌍 WA Intelligence Hub")
  
page = st.radio(
    "Navigate",
    [
        "News & Daily Intelligence",
        "Geopolitical Analysis",
        "Socratic Thinking Room",
        "Vocabulary Lab",
        "My Learning"
    ]
)

    st.divider()
    st.caption("Sources are retrieved from public RSS feeds. AI analysis requires a Groq API key.")
    st.caption("Set GROQ_API_KEY in .streamlit/secrets.toml or your environment.")

st.markdown('<div class="hero"><h1>World Affairs Intelligence Hub</h1><p>Understand events • Analyse power • Think independently</p></div>', unsafe_allow_html=True)
st.write("")

@st.cache_data(ttl=900, show_spinner=False)
def get_feed():
    return fetch_news()

try:
    articles = get_feed()
except Exception as e:
    articles = []
    st.error(f"News retrieval issue: {e}")

def article_card(a, show_button=True):
    with st.container(border=True):
        st.markdown(f"**{a['title']}**")
        st.caption(f"{a.get('source','Unknown source')} · {a.get('published','Date unavailable')} · {a.get('category','World')}")
        if a.get("summary"):
            st.write(a["summary"][:650] + ("…" if len(a["summary"]) > 650 else ""))
        st.markdown(f"[Open original report]({a['link']})")
        if show_button:
            if st.button("Analyse this story", key="analyse_"+str(abs(hash(a['link'])))):
                save_article(a)
                st.session_state["selected_article"] = a
                st.session_state["page_jump"] = "Geopolitical Analysis"
                st.rerun()

elif page == "Geopolitical Analysis":
    col1, col2, col3 = st.columns([2,1,1])
    with col1:
        category = st.selectbox("News category", ["All"] + CATEGORIES)
    with col2:
        st.metric("Stories retrieved", len(articles))
    with col3:
        if st.button("↻ Refresh news"):
            st.cache_data.clear()
            st.rerun()
    filtered = [a for a in articles if category == "All" or a.get("category") == category]
    if page == "Daily Briefing":
        st.subheader("Today's briefing")
        st.caption("A curated view of recent reports. Check publication dates and original sources.")
        filtered = filtered[:12]
    else:
        st.subheader("Live news feed")
        st.caption("Latest items available from the connected RSS feeds; refresh to check for updates.")
    if not filtered:
        st.warning("No stories were retrieved. Check your internet connection or try again later.")
    for a in filtered:
        article_card(a)

elif page == "Geopolitical Analysis":
    st.subheader("Behind the Headlines")
    st.write("Select a retrieved report or enter a topic. The AI should separate verified facts from interpretation and uncertainty.")
    selected = st.session_state.get("selected_article")
    if selected:
        st.info(f"Selected: {selected['title']}")
        title = selected["title"]
        context = selected.get("summary","")
        source = selected.get("link","")
        if st.button("Clear selected story"):
            st.session_state.pop("selected_article", None)
            st.rerun()
    else:
        title = st.text_input("Topic or headline", placeholder="e.g. Pakistan–Afghanistan tensions and US–Pakistan talks")
        context = st.text_area("Paste article text or background (optional)", height=130)
        source = st.text_input("Source URL (optional)")
    if st.button("Generate deep analysis", type="primary", disabled=not (title or context)):
        with st.spinner("Preparing geopolitical analysis..."):
            try:
                result = explain_article(title, context, source)
                st.markdown(result)
            except Exception as e:
                st.error(str(e))

elif page == "Socratic Thinking Room":
    st.subheader("Think like a policy analyst")
    topic = st.text_input("Topic", value="Pakistan–Afghanistan relations and Pakistan–US diplomacy")
    level = st.select_slider("Question difficulty", options=["Foundation","Intermediate","Advanced","Expert"], value="Advanced")
    if st.button("Ask me an analytical question", type="primary"):
        with st.spinner("Generating a challenging question..."):
            try:
                st.session_state["question"] = ask_analytical_question(topic, level)
                st.session_state["topic"] = topic
            except Exception as e:
                st.error(str(e))
    if st.session_state.get("question"):
        st.markdown("### Your question")
        st.markdown(st.session_state["question"])
        answer = st.text_area("Your analysis", key="student_answer", height=180,
                              placeholder="State your position, explain the interests of each actor, use evidence, and consider alternative explanations.")
        if st.button("Evaluate my reasoning", type="primary", disabled=len(answer.strip()) < 30):
            with st.spinner("Evaluating your argument..."):
                try:
                    feedback = evaluate_answer(st.session_state["topic"], st.session_state["question"], answer)
                    st.markdown(feedback)
                    save_progress(st.session_state["topic"], st.session_state["question"], answer, feedback)
                except Exception as e:
                    st.error(str(e))

elif page == "Vocabulary Lab":
    st.subheader("Advanced vocabulary from international affairs")
    st.write("Generate vocabulary from a story or a topic. Meanings include Urdu support and practical usage.")
    vocab_text = st.text_area("Paste a news excerpt or enter a topic", height=160,
                              placeholder="Paste an article excerpt or enter: sanctions, deterrence, strategic autonomy...")
    count = st.slider("Number of terms", 5, 12, 8)
    if st.button("Build vocabulary set", type="primary", disabled=not vocab_text.strip()):
        with st.spinner("Extracting terms..."):
            try:
                terms = extract_vocabulary(vocab_text, count)
                st.markdown(terms)
                save_vocab(vocab_text[:160], terms)
            except Exception as e:
                st.error(str(e))
    st.divider()
    st.markdown("#### Saved vocabulary sets")
    for item in list_vocab():
        with st.expander(item["created_at"] + " — " + item["topic"][:70]):
            st.markdown(item["content"])

elif page == "My Learning":
    st.subheader("Your learning record")
    st.markdown("#### Saved articles")
    saved = list_saved()
    if not saved:
        st.caption("Saved articles will appear here as this feature is expanded.")
    else:
        for a in saved:
            st.markdown(f"- [{a['title']}]({a['link']})")
    st.markdown("#### Analytical practice")
    progress = st.session_state.get("progress_cache", [])
    st.caption("Your submitted answers and feedback are stored locally in the SQLite database.")
    if progress:
        for p in progress:
            with st.expander(p["topic"]):
                st.markdown(p["feedback"])

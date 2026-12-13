import os
import re
import html
import streamlit as st
from groq import Groq

from database import (
    init_db,
    save_article,
    list_saved,
    save_vocab,
    list_vocab,
    save_progress
)

from news import fetch_news, CATEGORIES

from ai import (
    explain_article,
    ask_analytical_question,
    evaluate_answer,
    extract_vocabulary
)


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="World Affairs Intelligence Hub",
    page_icon="🌍",
    layout="wide"
)

init_db()


# =====================================================
# 2. CUSTOM DESIGN
# =====================================================

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.5rem;
        max-width: 1450px;
    }

    .hero {
        padding: 1.5rem;
        border-radius: 16px;
        background: linear-gradient(115deg, #102b45, #1e5470);
        color: white;
    }

    .hero h1 {
        color: white;
        margin-bottom: 5px;
    }

    .hero p {
        color: #d8e8f2;
        margin-bottom: 0;
    }

    .small-muted {
        color: #718096;
        font-size: 0.88rem;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# =====================================================
# 3. INITIALIZE SESSION STATE
# =====================================================

if "page" not in st.session_state:
    st.session_state["page"] = "News & Daily Intelligence"

if "selected_article" not in st.session_state:
    st.session_state["selected_article"] = None

if "question" not in st.session_state:
    st.session_state["question"] = None

if "topic" not in st.session_state:
    st.session_state["topic"] = ""

if "briefing_result" not in st.session_state:
    st.session_state["briefing_result"] = None


# =====================================================
# 4. SIDEBAR NAVIGATION
# =====================================================

pages = [
    "News & Daily Intelligence",
    "Geopolitical Analysis",
    "Socratic Thinking Room",
    "Vocabulary Lab",
    "My Learning"
]

with st.sidebar:
    st.title("🌍 WA Intelligence Hub")

    selected_page = st.radio(
        "Navigate",
        pages,
        index=pages.index(st.session_state["page"])
        if st.session_state["page"] in pages else 0
    )

    st.session_state["page"] = selected_page

    st.divider()

    st.caption(
        "News is retrieved from public RSS feeds. "
        "AI features require a Groq API key."
    )


# =====================================================
# 5. MAIN HEADER
# =====================================================

st.markdown(
    """
    <div class="hero">
        <h1>World Affairs Intelligence Hub</h1>
        <p>
            Understand events • Analyse power • Think independently
        </p>
    </div>
    """,
    unsafe_allow_html=True
)

st.write("")


# =====================================================
# 6. CLEAN RSS TEXT
# =====================================================

def clean_text(raw_text):
    """
    Remove HTML tags and unwanted characters
    from RSS titles and summaries.
    """

    if not raw_text:
        return ""

    text = str(raw_text)

    # Remove script and style blocks
    text = re.sub(
        r"<(script|style).*?>.*?</\1>",
        "",
        text,
        flags=re.IGNORECASE | re.DOTALL
    )

    # Remove HTML tags
    text = re.sub(r"<[^>]+>", " ", text)

    # Decode HTML entities
    text = html.unescape(text)

    # Normalize whitespace
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# =====================================================
# 7. RETRIEVE NEWS
# =====================================================

@st.cache_data(ttl=900, show_spinner=False)
def get_feed():
    return fetch_news()


try:
    articles = get_feed()

except Exception as e:
    articles = []
    st.error(f"News retrieval issue: {e}")


# Clean RSS content before displaying it
for article in articles:
    article["title"] = clean_text(article.get("title", ""))
    article["summary"] = clean_text(
        article.get("summary", "")
    )


# =====================================================
# 8. GROQ CONFIGURATION
# =====================================================

def get_groq_client():

    api_key = st.secrets.get(
        "GROQ_API_KEY",
        os.getenv("GROQ_API_KEY", "")
    )

    if not api_key:
        raise ValueError(
            "Groq API key is missing. Add GROQ_API_KEY "
            "in Streamlit Cloud Secrets."
        )

    return Groq(api_key=api_key)


def get_groq_model():

    return st.secrets.get(
        "GROQ_MODEL",
        os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    )


# =====================================================
# 9. AI DAILY NEWS BRIEFING
# =====================================================

def generate_daily_briefing(news_items):

    if not news_items:
        return "No news articles are currently available."

    client = get_groq_client()
    model = get_groq_model()

    news_context = ""

    for index, article in enumerate(news_items[:20], start=1):

        news_context += f"""
        NEWS {index}

        Title: {article.get('title', '')}

        Source: {article.get('source', '')}

        Category: {article.get('category', '')}

        Published: {article.get('published', '')}

        Summary: {article.get('summary', '')}

        Original report: {article.get('link', '')}

        ------------------------------
        """

    prompt = f"""
    You are an international affairs research analyst.

    Prepare a consolidated daily news intelligence briefing
    using ONLY the news information supplied below.

    IMPORTANT RULES:

    1. Do not invent facts, figures, events or quotations.
    2. Do not present assumptions as verified facts.
    3. Clearly distinguish reported facts from analysis.
    4. If information is insufficient, say so.
    5. Avoid repeating the same story.
    6. Prioritize important developments rather than simply
       following the order of the articles.
    7. Use clear, professional English.

    STRUCTURE:

    # Daily World Affairs Intelligence Briefing

    ## 1. Top Developments
    Identify the most important developments.

    ## 2. Pakistan
    Explain important developments concerning Pakistan.

    ## 3. International Affairs
    Summarize significant global political and diplomatic events.

    ## 4. Global Economy
    Explain important economic developments, if available.

    ## 5. Strategic Analysis
    Explain the interests of the main actors and the
    possible geopolitical significance of these events.
    Clearly label this as analysis, not confirmed fact.

    ## 6. Implications for Pakistan
    Explain potential political, economic, diplomatic
    and security implications.

    ## 7. What to Watch Next
    Identify developments that deserve monitoring.

    ## 8. Important Sources
    List the article titles and their publishers.

    NEWS INFORMATION:

    {news_context}
    """

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a careful, evidence-based "
                    "international affairs analyst."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.3,
        max_tokens=5000
    )

    return response.choices[0].message.content


# =====================================================
# 10. ARTICLE DISPLAY
# =====================================================

def article_card(article, show_button=True):

    with st.container(border=True):

        st.markdown(f"**{article['title']}**")

        st.caption(
            f"{article.get('source', 'Unknown source')} "
            f"· {article.get('published', 'Date unavailable')} "
            f"· {article.get('category', 'World')}"
        )

        summary = article.get("summary", "")

        if summary:

            st.write(
                summary[:700] +
                ("…" if len(summary) > 700 else "")
            )

        st.markdown(
            f"[Read original report]({article['link']})"
        )

        if show_button:

            button_key = (
                "analyse_"
                + str(abs(hash(article["link"])))
            )

            if st.button(
                "Analyse this story",
                key=button_key
            ):

                save_article(article)

                st.session_state["selected_article"] = article

                st.session_state["page"] = (
                    "Geopolitical Analysis"
                )

                st.rerun()


# =====================================================
# 11. NEWS & DAILY INTELLIGENCE
# =====================================================

if st.session_state["page"] == "News & Daily Intelligence":

    st.subheader("News & Daily Intelligence")

    st.caption(
        "One central news section for daily AI summaries "
        "and the latest available reports."
    )

    # News category filter
    col1, col2, col3 = st.columns([2, 1, 1])

    with col1:

        category = st.selectbox(
            "News category",
            ["All"] + CATEGORIES
        )

    with col2:

        st.metric(
            "Stories retrieved",
            len(articles)
        )

    with col3:

        if st.button("↻ Refresh news"):

            get_feed.clear()

            st.session_state["briefing_result"] = None

            st.rerun()

    filtered_articles = [
        article for article in articles
        if category == "All"
        or article.get("category") == category
    ]

    st.divider()

    # Two complementary views of the same feed
    briefing_tab, latest_tab = st.tabs(
        ["📊 Daily AI Briefing", "📰 Latest News"]
    )

    # -------------------------------------------------
    # DAILY AI BRIEFING
    # -------------------------------------------------

    with briefing_tab:

        st.markdown("### Today's Intelligence Briefing")

        st.write(
            "Generate one consolidated summary of the "
            "important available news instead of reading "
            "every article separately."
        )

        if not filtered_articles:

            st.warning(
                "No news articles are available for this category."
            )

        else:

            st.caption(
                f"Briefing based on {len(filtered_articles)} "
                "retrieved articles."
            )

            if st.button(
                "Generate Today's News Summary",
                type="primary"
            ):

                with st.spinner(
                    "Analysing news and preparing your briefing..."
                ):

                    try:

                        result = generate_daily_briefing(
                            filtered_articles
                        )

                        st.session_state["briefing_result"] = result

                    except Exception as e:

                        st.error(
                            f"Could not generate briefing: {e}"
                        )

            if st.session_state["briefing_result"]:

                st.divider()

                st.markdown(
                    st.session_state["briefing_result"]
                )

                st.download_button(
                    "Download Daily Briefing",
                    data=st.session_state["briefing_result"],
                    file_name="daily_world_affairs_briefing.md",
                    mime="text/markdown"
                )

    # -------------------------------------------------
    # LATEST NEWS
    # -------------------------------------------------

    with latest_tab:

        st.markdown("### Latest Available News")

        st.caption(
            "Latest reports retrieved from your connected "
            "RSS sources. Refresh to check for new articles."
        )

        if not filtered_articles:

            st.warning(
                "No news stories were retrieved. "
                "Try refreshing later."
            )

        else:

            for article in filtered_articles:

                article_card(article)


# =====================================================
# 12. GEOPOLITICAL ANALYSIS
# =====================================================

elif st.session_state["page"] == "Geopolitical Analysis":

    st.subheader("Behind the Headlines")

    st.write(
        "Understand the interests, strategies, motivations "
        "and possible consequences behind international events."
    )

    selected = st.session_state.get("selected_article")

    if selected:

        st.info(
            f"Selected story: {selected['title']}"
        )

        title = selected["title"]

        context = selected.get("summary", "")

        source = selected.get("link", "")

        if st.button("Clear selected story"):

            st.session_state["selected_article"] = None

            st.rerun()

    else:

        title = st.text_input(
            "Topic or headline",
            placeholder=(
                "Example: Pakistan-Afghanistan relations "
                "and regional security"
            )
        )

        context = st.text_area(
            "Paste article text or background information",
            height=150
        )

        source = st.text_input(
            "Source URL (optional)"
        )

    if st.button(
        "Generate Deep Analysis",
        type="primary",
        disabled=not (title or context)
    ):

        with st.spinner(
            "Preparing geopolitical analysis..."
        ):

            try:

                result = explain_article(
                    title,
                    context,
                    source
                )

                st.markdown(result)

            except Exception as e:

                st.error(
                    f"Analysis error: {e}"
                )


# =====================================================
# 13. SOCRATIC THINKING ROOM
# =====================================================

elif st.session_state["page"] == "Socratic Thinking Room":

    st.subheader("Think Like a Policy Analyst")

    st.write(
        "Develop independent thinking through difficult "
        "questions about politics, diplomacy and international affairs."
    )

    topic = st.text_input(
        "Topic",
        value=(
            "Pakistan-Afghanistan relations "
            "and Pakistan-US diplomacy"
        )
    )

    level = st.select_slider(
        "Question difficulty",
        options=[
            "Foundation",
            "Intermediate",
            "Advanced",
            "Expert"
        ],
        value="Advanced"
    )

    if st.button(
        "Ask Me an Analytical Question",
        type="primary"
    ):

        with st.spinner(
            "Generating a challenging question..."
        ):

            try:

                st.session_state["question"] = (
                    ask_analytical_question(topic, level)
                )

                st.session_state["topic"] = topic

            except Exception as e:

                st.error(str(e))

    if st.session_state.get("question"):

        st.markdown("### Your Question")

        st.markdown(
            st.session_state["question"]
        )

        answer = st.text_area(
            "Your analysis",
            key="student_answer",
            height=180,
            placeholder=(
                "State your position, explain the interests "
                "of each actor, use evidence and consider "
                "alternative explanations."
            )
        )

        if st.button(
            "Evaluate My Reasoning",
            type="primary",
            disabled=len(answer.strip()) < 30
        ):

            with st.spinner(
                "Evaluating your argument..."
            ):

                try:

                    feedback = evaluate_answer(
                        st.session_state["topic"],
                        st.session_state["question"],
                        answer
                    )

                    st.markdown(feedback)

                    save_progress(
                        st.session_state["topic"],
                        st.session_state["question"],
                        answer,
                        feedback
                    )

                except Exception as e:

                    st.error(str(e))


# =====================================================
# 14. VOCABULARY LAB
# =====================================================

elif st.session_state["page"] == "Vocabulary Lab":

    st.subheader(
        "Advanced Vocabulary from International Affairs"
    )

    st.write(
        "Learn difficult international affairs terminology "
        "with simple English explanations and practical usage."
    )

    vocab_text = st.text_area(
        "Paste a news excerpt or enter a topic",
        height=160,
        placeholder=(
            "Example: sanctions, deterrence, "
            "strategic autonomy, sovereignty..."
        )
    )

    count = st.slider(
        "Number of terms",
        5,
        12,
        8
    )

    if st.button(
        "Build Vocabulary Set",
        type="primary",
        disabled=not vocab_text.strip()
    ):

        with st.spinner(
            "Extracting important vocabulary..."
        ):

            try:

                terms = extract_vocabulary(
                    vocab_text,
                    count
                )

                st.markdown(terms)

                save_vocab(
                    vocab_text[:160],
                    terms
                )

            except Exception as e:

                st.error(str(e))

    st.divider()

    st.markdown("### Saved Vocabulary Sets")

    for item in list_vocab():

        with st.expander(
            item["created_at"]
            + " — "
            + item["topic"][:70]
        ):

            st.markdown(
                item["content"]
            )


# =====================================================
# 15. MY LEARNING
# =====================================================

elif st.session_state["page"] == "My Learning":

    st.subheader("Your Learning Record")

    st.markdown("### Saved Articles")

    saved = list_saved()

    if not saved:

        st.caption(
            "Saved articles will appear here."
        )

    else:

        for article in saved:

            st.markdown(
                f"- [{article['title']}]({article['link']})"
            )

    st.divider()

    st.markdown("### Analytical Practice")

    progress = st.session_state.get(
        "progress_cache",
        []
    )

    st.caption(
        "Your submitted answers are saved through "
        "the application's SQLite database."
    )

    if progress:

        for item in progress:

            with st.expander(item["topic"]):

                st.markdown(
                    item["feedback"]
                )

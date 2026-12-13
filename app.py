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

import re
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    HRFlowable
)


def create_pdf(title, content):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontSize=19,
        leading=24,
        alignment=TA_CENTER,
        spaceAfter=18
    )

    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontSize=13,
        leading=17,
        spaceBefore=12,
        spaceAfter=7,
        textColor=colors.HexColor("#1E5470")
    )

    body_style = ParagraphStyle(
        "CustomBody",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=14,
        spaceAfter=7
    )

    story = []

    story.append(
        Paragraph(escape(title), title_style)
    )

    story.append(
        HRFlowable(
            width="100%",
            thickness=1,
            color=colors.HexColor("#1E5470")
        )
    )

    story.append(Spacer(1, 15))

    for line in content.splitlines():

        line = line.strip()

        if not line:
            story.append(Spacer(1, 5))
            continue

        # Markdown headings
        if line.startswith("#"):

            heading = re.sub(r"^#+\s*", "", line)

            story.append(
                Paragraph(
                    escape(heading),
                    heading_style
                )
            )

        # Markdown bullet points
        elif line.startswith(("- ", "* ")):

            bullet = escape(line[2:])

            story.append(
                Paragraph(
                    "&#8226; " + bullet,
                    body_style
                )
            )

        else:

            # Remove basic Markdown formatting
            line = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
            line = re.sub(r"\*(.*?)\*", r"\1", line)
            line = re.sub(r"`(.*?)`", r"\1", line)

            story.append(
                Paragraph(
                    escape(line),
                    body_style
                )
            )

    document.build(story)

    buffer.seek(0)

    return buffer.getvalue()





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
# 2. CUSTOM CSS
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

    </style>
    """,
    unsafe_allow_html=True
)


# =====================================================
# 3. SESSION STATE
# =====================================================

DEFAULTS = {
    "page": "News & Daily Intelligence",
    "selected_article": None,
    "question": None,
    "topic": "",
    "briefing_result": None,
    "story_summaries": {}
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =====================================================
# 4. SIDEBAR
# =====================================================

PAGES = [
    "News & Daily Intelligence",
    "Geopolitical Analysis",
    "Socratic Thinking Room",
    "Vocabulary Lab",
    "My Learning"
]

with st.sidebar:

    st.title("🌍 WA Intelligence Hub")

    st.session_state["page"] = st.radio(
        "Navigate",
        PAGES,
        index=PAGES.index(st.session_state["page"])
    )

    st.divider()

    st.caption(
        "News is retrieved from public RSS feeds."
    )

    st.caption(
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

    if not raw_text:
        return ""

    text = str(raw_text)

    text = re.sub(
        r"<(script|style).*?>.*?</\1>",
        "",
        text,
        flags=re.IGNORECASE | re.DOTALL
    )

    text = re.sub(r"<[^>]+>", " ", text)

    text = html.unescape(text)

    text = re.sub(r"\s+", " ", text)

    return text.strip()


# =====================================================
# 7. GROQ CONFIGURATION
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
        os.getenv(
            "GROQ_MODEL",
            "openai/gpt-oss-120b"
        )
    )


# =====================================================
# 8. FETCH NEWS
# =====================================================

@st.cache_data(ttl=900, show_spinner=False)
def get_feed():

    return fetch_news()


try:

    articles = get_feed()

except Exception as e:

    articles = []

    st.error(
        f"News retrieval issue: {e}"
    )


# Clean all retrieved articles

for article in articles:

    article["title"] = clean_text(
        article.get("title", "")
    )

    article["summary"] = clean_text(
        article.get("summary", "")
    )


# =====================================================
# 9. DAILY AI BRIEFING
# =====================================================

def generate_daily_briefing(news_items):

    if not news_items:

        return "No news articles are currently available."

    client = get_groq_client()

    model = get_groq_model()

    news_context = []

    # Only five articles to reduce token consumption

    for index, article in enumerate(
        news_items[:5],
        start=1
    ):

        title = clean_text(
            article.get("title", "")
        )[:200]

        summary = clean_text(
            article.get("summary", "")
        )[:350]

        news_context.append(
            f"""
            STORY {index}

            Title: {title}

            Source: {article.get('source', '')}

            Category: {article.get('category', '')}

            Published: {article.get('published', '')}

            Summary: {summary}
            """
        )

    prompt = f"""
    Prepare a concise daily world affairs briefing.

    Use only the supplied information.

    Do not invent facts, figures or events.

    Clearly distinguish reported facts from analysis.

    STRUCTURE:

    # Daily World Affairs Intelligence Briefing

    ## 1. Top Developments
    Summarize the most important stories.

    ## 2. Pakistan
    Explain important developments concerning Pakistan.

    ## 3. International Affairs
    Explain important international developments.

    ## 4. Global Economy
    Explain economic developments if available.

    ## 5. Geopolitical Analysis
    Explain the interests of the main actors.
    Clearly identify this as analysis.

    ## 6. Implications for Pakistan
    Explain possible diplomatic, economic and
    security implications.

    ## 7. What to Watch Next
    Identify important developments to monitor.

    ## 8. Sources
    List the publishers and article titles.

    NEWS INFORMATION:

    {' '.join(news_context)}
    """

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a concise, evidence-based "
                    "international affairs analyst."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.3,
        max_tokens=1800
    )

    return response.choices[0].message.content


# =====================================================
# 10. SUMMARIZE STORY + VOCABULARY
# =====================================================

def summarize_story_with_vocabulary(article):

    client = get_groq_client()

    model = get_groq_model()

    title = clean_text(
        article.get("title", "")
    )[:250]

    summary = clean_text(
        article.get("summary", "")
    )[:2500]

    prompt = f"""
    You are an international affairs teacher.

    Explain the following news story to a student
    studying international relations.

    TITLE:
    {title}

    SOURCE:
    {article.get('source', '')}

    AVAILABLE ARTICLE INFORMATION:
    {summary}

    Prepare the following:

    # 1. Story Summary

    Explain the story in simple English.
    Target approximately 120-150 words.

    # 2. Key Points

    Give 4 important points.

    # 3. Why Does This Matter?

    Explain its political, economic, diplomatic
    or strategic significance.

    # 4. Main Actors and Their Interests

    Identify important countries or organizations
    and explain their interests where supported.

    # 5. Difficult Vocabulary

    Select 5-7 useful difficult words or expressions.

    For each word provide:

    - Word or expression
    - Simple English meaning
    - Sindhi meaning in Sindhi script
    - One easy English example sentence

    # 6. Analytical Question

    Ask one challenging question that develops
    independent thinking.

    IMPORTANT:

    Do not invent facts.
    Do not claim you have read the full article.
    Be honest about missing information.
    Use simple English.
    """

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a careful international "
                    "affairs educator."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.3,
        max_tokens=1600
    )

    return response.choices[0].message.content


# =====================================================
# 11. DISPLAY NEWS ARTICLE
# =====================================================

def article_card(article):

    article_link = article.get("link", "")

    story_key = str(abs(hash(article_link)))

    with st.container(border=True):

        st.markdown(
            f"**{article['title']}**"
        )

        st.caption(
            f"{article.get('source', 'Unknown source')} "
            f"· {article.get('published', 'Date unavailable')} "
            f"· {article.get('category', 'World')}"
        )

        summary = article.get("summary", "")

        if summary:

            st.write(
                summary[:650]
                + ("…" if len(summary) > 650 else "")
            )

        if article_link:

            st.markdown(
                f"[Read original report]({article_link})"
            )

        col1, col2 = st.columns(2)

        # ---------------------------------------------
        # ANALYSE STORY
        # ---------------------------------------------

        with col1:

            if st.button(
                "Analyse this story",
                key=f"analyse_{story_key}",
                use_container_width=True
            ):

                save_article(article)

                st.session_state["selected_article"] = article

                st.session_state["page"] = (
                    "Geopolitical Analysis"
                )

                st.rerun()

        # ---------------------------------------------
        # SUMMARY + VOCABULARY
        # ---------------------------------------------

        with col2:

            if st.button(
                "Summarize + Vocabulary",
                key=f"summary_{story_key}",
                use_container_width=True
            ):

                try:

                    with st.spinner(
                        "Preparing story summary and vocabulary..."
                    ):

                        result = summarize_story_with_vocabulary(
                            article
                        )

                        st.session_state["story_summaries"][
                            article_link
                        ] = result

                except Exception as e:

                    st.error(
                        f"Could not summarize story: {e}"
                    )

        # Display generated summary

        saved_summary = st.session_state[
            "story_summaries"
        ].get(article_link)

        if saved_summary:

            with st.expander(
                "Story Summary and Difficult Vocabulary",
                expanded=True
            ):

                st.markdown(
                    saved_summary
                )

                st.download_button(
                    "Download Story Summary",
                    data=saved_summary,
                    file_name="story_summary.md",
                    mime="text/markdown",
                    key=f"download_{story_key}"
                )


# =====================================================
# 12. NEWS & DAILY INTELLIGENCE
# =====================================================

if st.session_state["page"] == "News & Daily Intelligence":

    st.subheader(
        "News & Daily Intelligence"
    )

    st.write(
        "Read the latest reports and generate "
        "one consolidated daily intelligence briefing."
    )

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
        article
        for article in articles
        if category == "All"
        or article.get("category") == category
    ]

    st.divider()

    briefing_tab, latest_tab = st.tabs(
        [
            "📊 Daily AI Briefing",
            "📰 Latest News"
        ]
    )

    # =================================================
    # DAILY BRIEFING TAB
    # =================================================

    with briefing_tab:

        st.markdown(
            "### Today's Intelligence Briefing"
        )

        st.caption(
            "AI summarizes up to five available news stories."
        )

        if not filtered_articles:

            st.warning(
                "No news articles are available."
            )

        else:

            st.info(
                f"Available articles: {len(filtered_articles)}. "
                "The briefing uses up to five stories."
            )

            if st.button(
                "Generate Today's News Summary",
                type="primary"
            ):

                try:

                    with st.spinner(
                        "Preparing your daily briefing..."
                    ):

                        result = generate_daily_briefing(
                            filtered_articles
                        )

                        st.session_state[
                            "briefing_result"
                        ] = result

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

    # =================================================
    # LATEST NEWS TAB
    # =================================================

    with latest_tab:

        st.markdown(
            "### Latest Available News"
        )

        st.caption(
            "Latest reports retrieved from your RSS feeds."
        )

        if not filtered_articles:

            st.warning(
                "No news stories were retrieved."
            )

        else:

            for article in filtered_articles:

                article_card(article)


# =====================================================
# 13. GEOPOLITICAL ANALYSIS
# =====================================================

elif st.session_state["page"] == "Geopolitical Analysis":

    st.subheader(
        "Behind the Headlines"
    )

    st.write(
        "Understand the interests, strategies, motivations "
        "and possible consequences behind international events."
    )

    selected = st.session_state.get(
        "selected_article"
    )

    if selected:

        st.info(
            f"Selected story: {selected['title']}"
        )

        title = selected["title"]

        context = selected.get(
            "summary",
            ""
        )

        source = selected.get(
            "link",
            ""
        )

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

        try:

            with st.spinner(
                "Preparing geopolitical analysis..."
            ):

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
# 14. SOCRATIC THINKING ROOM
# =====================================================

elif st.session_state["page"] == "Socratic Thinking Room":

    st.subheader(
        "Think Like a Policy Analyst"
    )

    st.write(
        "Develop independent thinking through challenging "
        "questions about politics, diplomacy and world affairs."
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

        try:

            with st.spinner(
                "Generating a challenging question..."
            ):

                st.session_state["question"] = (
                    ask_analytical_question(
                        topic,
                        level
                    )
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

            try:

                with st.spinner(
                    "Evaluating your argument..."
                ):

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
# 15. VOCABULARY LAB
# =====================================================

elif st.session_state["page"] == "Vocabulary Lab":

    st.subheader(
        "Advanced Vocabulary from International Affairs"
    )

    st.write(
        "Learn difficult international affairs terminology "
        "with simple English explanations."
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

        try:

            with st.spinner(
                "Extracting important vocabulary..."
            ):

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

    st.markdown(
        "### Saved Vocabulary Sets"
    )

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
# 16. MY LEARNING
# =====================================================

elif st.session_state["page"] == "My Learning":

    st.subheader(
        "Your Learning Record"
    )

    st.markdown(
        "### Saved Articles"
    )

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

    st.markdown(
        "### Analytical Practice"
    )

    progress = st.session_state.get(
        "progress_cache",
        []
    )

    st.caption(
        "Your submitted answers and feedback are stored "
        "through the SQLite database."
    )

    if progress:

        for item in progress:

            with st.expander(
                item["topic"]
            ):

                st.markdown(
                    item["feedback"]
                )

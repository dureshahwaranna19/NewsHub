import os
import streamlit as st
from groq import Groq

def _client():
    key = None
    try:
        key = st.secrets.get("GROQ_API_KEY")
    except Exception:
        pass
    key = key or os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("Groq API key not found. Add GROQ_API_KEY to .streamlit/secrets.toml or your environment.")
    return Groq(api_key=key)

def _model():
    try:
        return st.secrets.get("GROQ_MODEL", "llama-3.3-70b-versatile")
    except Exception:
        return os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

SYSTEM = """You are a rigorous international-relations tutor and geopolitical analyst.
Use clear English and include Urdu meanings for difficult terms where useful.
Never invent current facts, dates, quotations, casualty figures, or official positions.
Separate: (1) verified information supplied in the prompt, (2) reasonable analysis,
(3) unverified claims and uncertainty. Do not claim to have independently verified
the article. Identify missing evidence and competing explanations. Avoid conspiracy
framing. Explain national interests, actors, leverage, domestic constraints, regional
implications, implications for Pakistan, scenarios, and what evidence to watch.
Be balanced and intellectually challenging."""

def _ask(user_prompt, temperature=0.35):
    response = _client().chat.completions.create(
        model=_model(),
        messages=[{"role":"system","content":SYSTEM},{"role":"user","content":user_prompt}],
        temperature=temperature,
    )
    return response.choices[0].message.content

def explain_article(title, context="", source=""):
    return _ask(f"""Analyse this topic/report in depth.
Headline/topic: {title}
Provided article summary/context: {context}
Original source URL: {source}

Use these headings:
1. What happened? (only based on supplied information; flag gaps)
2. Background and historical context
3. Main actors and their interests
4. Strategic calculations and possible motives (label interpretations)
5. Who gains, who loses, and how?
6. Domestic political constraints
7. Regional and global implications
8. Implications for Pakistan
9. Three plausible future scenarios (not predictions)
10. Evidence to monitor and questions that remain unanswered
11. Difficult vocabulary: 5 terms with simple English, Urdu meaning, and example sentence
12. A balanced conclusion.
Do not invent details if context is insufficient.""", 0.25)

def ask_analytical_question(topic, level):
    return _ask(f"""Create ONE challenging Socratic question about: {topic}.
Difficulty: {level}.
The question must require analysis of actors, interests, evidence, power, trade-offs,
alternative explanations and possible policy choices. Do not provide the answer or
hints yet. Ask only one main question.""", 0.55)

def evaluate_answer(topic, question, answer):
    return _ask(f"""Evaluate this learner's geopolitical reasoning.
Topic: {topic}
Question: {question}
Learner's answer: {answer}

Assess:
- factual discipline and evidence (0-5)
- understanding of actors and interests (0-5)
- causal reasoning (0-5)
- alternative perspectives (0-5)
- policy judgement (0-5)
Give a total out of 25, identify strong points, missing dimensions, unsupported assumptions,
one counterargument the learner should consider, an improved answer outline, and ONE
follow-up Socratic question. Be constructive, not flattering. Do not grade political agreement.""", 0.25)

def extract_vocabulary(text, count=8):
    return _ask(f"""Extract exactly {count} useful advanced words or expressions from this
international-affairs text/topic. For each give: term, pronunciation (simple respelling),
part of speech, plain-English meaning, Urdu meaning, synonym, antonym where appropriate,
one international-affairs example sentence, and a short fill-in-the-blank exercise.
Prefer useful terms such as diplomatic leverage, escalation, deterrence, sovereignty,
contingency, rapprochement, coercion, strategic autonomy. Do not invent quotations.
Text/topic:
{text}""", 0.2)

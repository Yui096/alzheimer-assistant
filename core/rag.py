"""Memory assistant (RAG) for one patient.

Retrieval: the patient's caretaker-added memories are ranked by word
overlap with the question (simple, explainable lexical retrieval — no
embeddings service needed). The top matches, plus the patient's known
people, become the context for a Groq LLM call.

Generation: Groq's openai/gpt-oss-120b (Groq's own recommended replacement
for the retired llama-3.3-70b-versatile, shut down 16 Aug 2026), instructed
to answer ONLY from that context, in short simple sentences, and to say it
does not know when the memories do not contain the answer. Nothing is
invented. The model id is overridable via the GROQ_MODEL env var so a
future Groq retirement is a one-line .env change, not a code change.

The Groq key is read from the GROQ_API_KEY environment variable at call
time — never hard-code it, and never commit it.
"""

import os
import re

from .models import MemoryDocument

# Groq retired llama-3.3-70b-versatile on 16 Aug 2026 (free/dev keys get
# a 404 for it now). openai/gpt-oss-120b is Groq's recommended replacement.
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
TOP_N = 5

# Small words that carry no meaning for matching.
STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "am", "be", "been",
    "do", "does", "did", "what", "who", "whom", "whose", "which", "when",
    "where", "why", "how", "my", "your", "his", "her", "their", "our",
    "i", "me", "you", "he", "she", "it", "we", "they", "and", "or",
    "but", "of", "to", "in", "on", "at", "for", "with", "about", "from",
    "by", "as", "is", "tell", "please", "can", "could", "would", "know",
}

SYSTEM_PROMPT = (
    "You are a kind memory assistant for an elderly person with Alzheimer's "
    "disease. Answer ONLY using the memories and people listed below. "
    "Use short, simple sentences and plain words. "
    "If the answer is not in the memories, say: "
    "\"I don't know that yet. Please ask your caretaker to add it.\" "
    "Never invent names, dates or facts."
)


class GroqNotConfigured(Exception):
    """GROQ_API_KEY is not set in the environment."""


def _words(text):
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {w for w in words if w not in STOPWORDS and len(w) > 1}


def retrieve_memories(profile, question, top_n=TOP_N):
    """
    Rank the patient's memories by word overlap with the question.
    Returns [(memory, score), ...] with score > 0, best first.
    """
    question_words = _words(question)
    scored = []
    for memory in MemoryDocument.objects.filter(patient=profile):
        memory_words = _words(f"{memory.title} {memory.content}")
        score = len(question_words & memory_words)
        if score:
            scored.append((memory, score))
    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[:top_n]


def build_context(profile, retrieved):
    lines = []
    for memory, score in retrieved:
        lines.append(f"- {memory.title}: {memory.content}".strip())
    people = profile.known_people.all()
    if people:
        lines.append("\nPeople this patient knows:")
        for person in people:
            lines.append(
                f"- {person.name} ({person.relationship})"
                + (f": {person.notes}" if person.notes else "")
            )
    return "\n".join(lines)


def get_groq_client():
    """Create a Groq client from GROQ_API_KEY, or raise if it is missing."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise GroqNotConfigured(
            "GROQ_API_KEY is not set. Add it to the .env file and restart the server."
        )
    from groq import Groq

    return Groq(api_key=api_key)


def answer_question(profile, question, client=None):
    """
    Answer a patient's question from their own memories.
    Returns {"answer": str, "sources": [memory titles]}.
    `client` is injectable so tests can pass a fake Groq client.
    """
    retrieved = retrieve_memories(profile, question)
    context = build_context(profile, retrieved)

    if client is None:
        client = get_groq_client()

    if not retrieved and not profile.known_people.exists():
        return {
            "answer": (
                "I don't know that yet. Please ask your caretaker to add it."
            ),
            "sources": [],
        }

    user_message = (
        f"Memories and people:\n{context}\n\n"
        f"Question: {question}\n\nAnswer in short, simple sentences."
    )

    completion = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.2,
        max_tokens=500,
    )
    answer = completion.choices[0].message.content.strip()

    return {
        "answer": answer,
        "sources": [memory.title for memory, _ in retrieved],
    }

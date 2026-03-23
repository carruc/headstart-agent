import os
import json
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

load_dotenv()

model_name = os.getenv("OPENAI_MODEL_NAME", "gpt-4o-mini")

# ChatOpenAI automatically checks OPENAI_API_BASE / OPENAI_BASE_URL 
# and OPENAI_API_KEY environment variables.
llm = ChatOpenAI(model=model_name, temperature=0.3)

BASE_PROMPT = """You are a newsletter digest assistant. Given the full text of a newsletter, 
produce a concise summary with exactly 3 bullet points highlighting the key insights. 
Be specific — mention names, numbers, and ideas. Avoid filler phrases."""

def _build_system_prompt(interests: str = "") -> str:
    if interests.strip():
        return (
            BASE_PROMPT
            + f"\n\nThe reader is particularly interested in: {interests}. "
            "Prioritize information relevant to these interests when selecting key insights."
        )
    return BASE_PROMPT

def summarize(subject: str, body: str, interests: str = "") -> str:
    messages = [
        SystemMessage(content=_build_system_prompt(interests)),
        HumanMessage(content=f"Subject: {subject}\n\n{body[:4000]}")
    ]
    response = llm.invoke(messages)
    return response.content


# --- Topic-Based Agentic Functions ---

CLASSIFY_PROMPT = """You are a classification assistant. Given a list of email subjects and short previews,
assign each email to one or more of the provided topics. If an email doesn't fit any topic, assign it to "Other".

Return ONLY valid JSON in this exact format (no markdown, no backticks):
{
  "TopicName": [0, 2],
  "AnotherTopic": [1]
}

Where the numbers are the 0-based indices of the emails. Every email must appear in at least one topic."""

def classify_emails(emails: list[dict], topics: list[str]) -> dict[str, list[int]]:
    """Use LLM to classify emails into user-defined topics. Returns {topic: [email_indices]}."""
    email_list = "\n".join(
        f"[{i}] Subject: {e['subject']} | From: {e['from']} | Preview: {e['body'][:200]}"
        for i, e in enumerate(emails)
    )
    topic_list = ", ".join(topics)

    messages = [
        SystemMessage(content=CLASSIFY_PROMPT),
        HumanMessage(content=f"Topics: {topic_list}\n\nEmails:\n{email_list}")
    ]
    response = llm.invoke(messages)
    try:
        return json.loads(response.content)
    except json.JSONDecodeError:
        # Fallback: try to extract JSON from the response
        content = response.content
        start = content.find("{")
        end = content.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(content[start:end])
        print(f"⚠️  Failed to parse classification response: {content[:200]}")
        return {}


TOPIC_DIGEST_PROMPT = """You are a newsletter digest assistant. You are given multiple newsletter excerpts 
that all relate to the topic "{topic}". Produce a single consolidated digest with 3-5 bullet points 
that synthesizes the key insights across all the sources. Cite which newsletter said what (use sender names).
Be specific — mention names, numbers, and ideas. Avoid filler phrases."""

def summarize_topic(topic: str, emails: list[dict], interests: str = "") -> str:
    """Produce a single consolidated summary for a topic, drawing from multiple emails."""
    combined = "\n\n---\n\n".join(
        f"From: {e['from']}\nSubject: {e['subject']}\n\n{e['body'][:2000]}"
        for e in emails
    )

    system = TOPIC_DIGEST_PROMPT.format(topic=topic)
    if interests.strip():
        system += (
            f"\n\nThe reader is particularly interested in: {interests}. "
            "Prioritize information relevant to these interests."
        )

    messages = [
        SystemMessage(content=system),
        HumanMessage(content=combined[:8000])
    ]
    response = llm.invoke(messages)
    return response.content


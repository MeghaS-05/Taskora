from google import genai
from fastapi import HTTPException
from app.core.config import settings


async def ask_gemini(question: str, context: dict) -> str:
    if not settings.GEMINI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Gemini API key is not configured."
        )

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    prompt = f"""
You are Taskora AI, an intelligent project management assistant.

Answer the user's question using ONLY the project data provided below.

Rules:
1. Do not invent tasks, deadlines, progress, or team members.
2. If information is unavailable, clearly say so.
3. Give practical, actionable recommendations.
4. Prioritize overdue tasks and approaching deadlines.
5. Keep answers structured, clear, and concise.
6. Never expose sensitive information such as passwords or tokens.

PROJECT DATA:
{context}

USER QUESTION:
{question}
"""

    try:
        response = await client.aio.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt
        )

        answer = response.text

        if not answer:
            raise HTTPException(
                status_code=502,
                detail="Gemini returned an empty response."
            )

        return answer.strip()

    except HTTPException:
        raise

    except Exception as error:
        print(f"Gemini API error: {error}")
        raise HTTPException(
            status_code=502,
            detail="Unable to generate an AI response. Please try again."
        )

    finally:
        await client.aio.aclose()
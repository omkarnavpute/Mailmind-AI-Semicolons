from langchain_google_genai import ChatGoogleGenerativeAI
from core.config import GEMINI_API_KEY, GEMINI_MODEL, MAX_OUTPUT_TOKENS, TEMPERATURE

class AIProvider:
    def __init__(self, model: str = GEMINI_MODEL):
        if not GEMINI_API_KEY:
            raise ValueError("Gemini API key not found. Set GEMINI_API_KEY in your .env file.")

        # ✅ Explicitly pass the API key (avoids DefaultCredentialsError)
        self.model = ChatGoogleGenerativeAI(
            model=model,
            google_api_key=GEMINI_API_KEY,
            max_output_tokens=MAX_OUTPUT_TOKENS,
            temperature=TEMPERATURE,
        )

    def generate(self, prompt: str) -> str:
        response = self.model.invoke(prompt)
        return response.content.strip()

    def summarize_email(self, subject: str, body: str) -> str:
        prompt = (
            "Summarize the following email in 2-3 sentences.\n"
            f"Subject: {subject}\n\nBody:\n{body}\n\nSummary:"
        )
        return self.generate(prompt)

    def draft_reply(self, subject: str, body: str, tone="professional and concise") -> str:
        prompt = (
            f"Write a reply to the email below in a {tone} tone, keep it short "
            "(3-6 sentences) and include a polite sign-off.\n\n"
            f"Subject: {subject}\n\nBody:\n{body}\n\nReply:"
        )
        return self.generate(prompt)

import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai


PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env", override=False)


def main():
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "").strip()

    if not api_key:
        raise SystemExit("GEMINI_API_KEY is missing.")

    if not model:
        raise SystemExit("GEMINI_MODEL is missing.")

    print(f"Testing model: {model}")

    with genai.Client(api_key=api_key) as client:
        response = client.models.generate_content(
            model=model,
            contents="Reply with exactly: Connection successful",
        )

    if not response.text:
        raise RuntimeError("The API returned no text response.")

    print(response.text.strip())


if __name__ == "__main__":
    main()
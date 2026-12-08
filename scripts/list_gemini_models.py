import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai


PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env", override=False)


def main():
    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    if not api_key:
        raise SystemExit(
            "GEMINI_API_KEY is missing from the environment or .env."
        )

    with genai.Client(api_key=api_key) as client:
        for model in client.models.list():
            actions = model.supported_actions or []

            if "generateContent" in actions and model.name:
                model_id = model.name.removeprefix("models/")
                print(model_id)


if __name__ == "__main__":
    main()
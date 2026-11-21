import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.sql_generator import generate_sql_proposal


def main():
    if len(sys.argv) < 2:
        raise SystemExit(
            'Usage: python scripts/try_sql_generation.py '
            '"Your business question"'
        )

    question = " ".join(sys.argv[1:])

    proposal = generate_sql_proposal(question)

    print(proposal.model_dump_json(indent=2))
    print("\nSQL was proposed only; it was not executed.")


if __name__ == "__main__":
    main()
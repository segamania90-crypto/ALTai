#!/usr/bin/env python3
"""
Generate demo responses for AI explanations.
Creates/updates core/demo_responses.json with keys like "P0171_ru".
Usage:
  python scripts/gen_demo_responses.py                # all 10 codes x 3 langs
  python scripts/gen_demo_responses.py P0117 P0118    # only these codes x 3 langs
"""
import os
import sys
import time
import json

# Check for demo mode flag
if os.getenv("ALTAI_DEMO") == "1":
    print("ALTAI_DEMO is set. Skipping generation (demo mode active).")
    sys.exit(0)

# Add project root to path
project_root = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, project_root)

from core.ai_explain import get_ai_explanation
from db.db_lookup import get_code_info

ALL_CODES = [
    "P0171", "P0172", "P0300", "P0301", "P0420",
    "P0117", "P0118", "P0217", "P0442", "P0562",
]
LANGS = ["en", "ru", "es"]

# Error prefixes to detect failed responses
ERROR_PREFIXES = (
    "Ошибка",           # Russian errors
    "Error",            # English errors
    "La IA no está",    # Spanish 402/429
    "AI is unavailable",# English 402/429
    "AI сейчас недоступен", # Russian 402/429
)

def is_error_response(text: str) -> bool:
    """Check if response indicates an error."""
    stripped = text.lstrip()
    return any(stripped.startswith(prefix) for prefix in ERROR_PREFIXES)


def load_existing_responses(path: str) -> dict:
    """Load existing demo_responses.json if present."""
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def main():
    # Determine which codes to process
    cli_codes = [arg.upper() for arg in sys.argv[1:]]
    if cli_codes:
        # Validate
        invalid = [c for c in cli_codes if c not in ALL_CODES]
        if invalid:
            print(f"Unknown codes: {invalid}. Valid: {ALL_CODES}")
            sys.exit(1)
        codes = cli_codes
        print(f"Partial update for codes: {codes}")
    else:
        codes = ALL_CODES
        print("Full generation for all codes.")

    # Load existing responses
    out_path = os.path.normpath(os.path.join(
        os.path.dirname(__file__), "..", "core", "demo_responses.json"
    ))
    existing = load_existing_responses(out_path)

    results = dict(existing)  # start with existing
    skipped = []
    updated = 0

    total = len(codes) * len(LANGS)
    print(f"Generating {total} responses...")

    for i, code in enumerate(codes):
        for lang in LANGS:
            # Get description from database in the target language
            info = get_code_info(code, lang)
            if info:
                description = info[1]
            else:
                # Fallback: use English description from DB
                info_en = get_code_info(code, "en")
                description = info_en[1] if info_en else code

            print(f"  [{i * len(LANGS) + LANGS.index(lang) + 1}/{total}] {code} ({lang})...", end=" ", flush=True)

            try:
                response = get_ai_explanation(
                    code=code,
                    description=description,
                    lang=lang,
                    vehicle_info="",
                    symptoms="",
                    live_data=""
                )
            except Exception as e:
                response = f"Ошибка при запросе к AI: {e}"

            if is_error_response(response):
                print("SKIPPED (error)")
                skipped.append(f"{code}_{lang}: {response[:100]}")
            else:
                print("OK")
                results[f"{code}_{lang}"] = response
                updated += 1

            time.sleep(1)  # rate limit courtesy

    # Write results (merged)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"\nDone. Total in file: {len(results)} (updated this run: {updated}) | Skipped this run: {len(skipped)}")
    if skipped:
        print("\nSkipped responses:")
        for s in skipped:
            print(f"  - {s}")


if __name__ == "__main__":
    main()
import os, sys, json, time, sqlite3
import requests
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(override=True)
API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL = os.getenv("OPENROUTER_MODEL")
if not API_KEY or not MODEL:
    sys.exit("Add OPENROUTER_API_KEY and OPENROUTER_MODEL to .env")
URL = "https://openrouter.ai/api/v1/chat/completions"
BATCH = 40
max_batches = int(sys.argv[1]) if len(sys.argv) > 1 else 10**9

db = sqlite3.connect("db/codes.db")
cols = [r[1] for r in db.execute("PRAGMA table_info(dtc_codes)")]
if "translated_auto" not in cols:
    db.execute("ALTER TABLE dtc_codes ADD COLUMN translated_auto INTEGER DEFAULT 0")
    db.commit()

rows = db.execute(
    "SELECT code, description FROM dtc_codes "
    "WHERE description IS NOT NULL AND description <> '' "
    "AND (description_ru IS NULL OR description_ru = '' "
    "OR description_es IS NULL OR description_es = '') ORDER BY code"
).fetchall()
print("Model:", MODEL)
print("To translate:", len(rows))

PROMPT = (
    "You translate OBD-II diagnostic trouble code descriptions for a car diagnostic app. "
    "Translate each English description into Russian (ru) and Spanish (es). "
    "Use correct technical automotive terminology, keep it short, keep abbreviations "
    "such as MAF, EGR, O2, VVT unchanged. Do not add explanations. "
    "Return ONLY a JSON array of objects with keys: code, ru, es. "
    "Keep the code value exactly as given.\n\nInput:\n"
)


def parse(text):
    text = text.replace("```json", "").replace("```", "").strip()
    return json.loads(text[text.find("["):text.rfind("]") + 1])


def translate(batch):
    payload = json.dumps([{"code": c, "en": d} for c, d in batch], ensure_ascii=False)
    for attempt in range(1, 4):
        try:
            r = requests.post(
                URL,
                headers={"Authorization": f"Bearer {API_KEY}"},
                json={"model": MODEL, "messages": [{"role": "user", "content": PROMPT + payload}]},
                timeout=180,
            )
            if r.status_code in (402, 429):
                # лимит: повторы только тратят дневной запас, поэтому сразу стоп
                print("  limit reached:", r.text[:150])
                return None
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"] or ""
            data = parse(text)
            return {x["code"]: (x["ru"], x["es"]) for x in data}
        except Exception as e:
            print("  error:", str(e)[:150], "- retry", attempt)
            time.sleep(15 * attempt)
    return None


done = 0
for i in range(0, len(rows), BATCH):
    if i // BATCH >= max_batches:
        break
    batch = rows[i:i + BATCH]
    res = translate(batch)
    if res is None:
        print("Stopped. Run again later, it continues from where it stopped.")
        break
    n = 0
    for code, _ in batch:
        if code in res and res[code][0] and res[code][1]:
            db.execute(
                "UPDATE dtc_codes SET description_ru=?, description_es=?, translated_auto=1 WHERE code=?",
                (res[code][0], res[code][1], code),
            )
            n += 1
    db.commit()
    done += n
    print(f"Batch {i // BATCH + 1}: saved {n}/{len(batch)}")
    time.sleep(4)
print("Done. Saved:", done)
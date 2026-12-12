import os, sys, json, time, sqlite3
from dotenv import load_dotenv
from google import genai
from google.genai import types

sys.stdout.reconfigure(encoding="utf-8")
load_dotenv(override=True)
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3-flash-preview"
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
print("To translate:", len(rows))

PROMPT = (
    "You translate OBD-II diagnostic trouble code descriptions for a car diagnostic app. "
    "Translate each English description into Russian (ru) and Spanish (es). "
    "Use correct technical automotive terminology, keep it short, keep abbreviations "
    "such as MAF, EGR, O2, VVT unchanged. Do not add explanations. "
    "Return ONLY a JSON array of objects with keys: code, ru, es. "
    "Keep the code value exactly as given.\n\nInput:\n"
)

def translate(batch):
    payload = json.dumps([{"code": c, "en": d} for c, d in batch], ensure_ascii=False)
    for attempt in range(1, 6):
        try:
            r = client.models.generate_content(
                model=MODEL,
                contents=PROMPT + payload,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            data = json.loads(r.text)
            return {x["code"]: (x["ru"], x["es"]) for x in data}
        except Exception as e:
            print("  error:", str(e)[:150], "- retry", attempt)
            time.sleep(20 * attempt)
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

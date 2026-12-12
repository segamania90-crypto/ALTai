import glob, sys
sys.stdout.reconfigure(encoding="utf-8")
from db.db_lookup import get_code_info
from elm import obd_message

files = sorted(glob.glob("scenario_*.py") + glob.glob("scenarios/scenario_*.py"))
ok = 0
bad = 0
for f in files:
    for lst in (obd_message.DTC_STORED, obd_message.DTC_PENDING, obd_message.DTC_PERMANENT):
        lst[:] = []
    try:
        with open(f, encoding="utf-8") as fh:
            exec(fh.read(), {})
    except Exception as e:
        print(f, "-> ERROR:", e)
        bad += 1
        continue
    stored = ["P" + c for c in obd_message.DTC_STORED[1:]]
    pending = ["P" + c for c in obd_message.DTC_PENDING[1:]]
    print(f)
    problem = False
    for kind, codes in (("stored", stored), ("pending", pending)):
        for code in codes:
            found = get_code_info(code) is not None
            print("   ", kind, code, "in db" if found else "NOT IN DB")
            if not found:
                problem = True
    if problem:
        bad += 1
    else:
        ok += 1
print("OK:", ok, "| problems:", bad)
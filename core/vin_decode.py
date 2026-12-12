import json
import urllib.request
import urllib.error

VPIC_URL = "https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVinValues/{vin}?format=json"


def decode_vin(vin, timeout=10):
    """VIN -> dict(make, model, year, engine) or None.

    None means: bad VIN format or no answer from the service (network error).
    A dict with all values None means: the service answered but knows nothing.
    """
    vin = (vin or "").strip().upper()
    if len(vin) != 17:
        return None
    try:
        with urllib.request.urlopen(VPIC_URL.format(vin=vin), timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
        row = data["Results"][0]
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, IndexError):
        return None

    def clean(key):
        return (row.get(key) or "").strip() or None

    engine = clean("EngineModel")
    if not engine:
        parts = []
        disp = clean("DisplacementL")
        cyl = clean("EngineCylinders")
        if disp:
            try:
                parts.append(f"{float(disp):.1f}L")
            except ValueError:
                pass
        if cyl:
            parts.append(f"{cyl} cyl")
        engine = " ".join(parts) or None

    return {
        "make": clean("Make"),
        "model": clean("Model"),
        "year": clean("ModelYear"),
        "engine": engine,
    }

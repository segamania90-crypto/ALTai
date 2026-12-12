# ALTai — OBD2 Car Diagnostics with AI Explanations

> **Prototype, version 0.1.0.** Tested only on the ELM327 emulator, **NOT on a real car or a real OBD2 adapter**. Do not rely on it for real repair decisions.

ALTai is a **local web application (Streamlit, opens in the browser)** for reading and clearing OBD-II diagnostic trouble codes (DTCs), viewing live sensor data, and getting AI-powered explanations of what the codes mean in plain language with practical next steps.

---

## Screenshots

![Errors tab](docs/screenshots/errors.png)

![Live data tab](docs/screenshots/live.png)

---

## Features

| Area | Capabilities |
|------|--------------|
| **Connection** | ELM327 over TCP (emulator) or serial COM port; port selection in the UI; real COM ports not tested yet |
| **Code reading** | Stored codes (mode 03) and pending codes (mode 07) |
| **Freeze frame** | Reads the snapshot captured when a code was set (RPM, coolant temp, speed, load, fuel trims, throttle, intake temp) |
| **Live data & charts** | Coolant temperature, system voltage, RPM, fuel trims (STFT/LTFT), air data (MAP, MAF, throttle position), oxygen sensors (B1S2, wideband voltage/current); 30-second line charts for RPM, temp, voltage |
| **Clear codes** | Clears DTCs with warning about readiness monitors; auto-saves a visit report (codes, freeze frame, mileage, symptoms) to `reports/` and to the SQLite history DB |
| **Vehicle history** | SQLite database (`db/history.db`) storing VIN, make/model/year/engine, license plate, mileage, and all past diagnostics; shows dynamics (resolved / new / persistent codes) between visits |
| **DTC database** | ~2066 standard SAE codes (P/C/B/U) with descriptions in **English, Russian, Spanish** (RU/ES are machine-translated and may contain errors) |
| **AI explanation (per code)** | Sends code, description, vehicle info, driver symptoms, and live data to **openai/gpt-4o-mini via OpenRouter**; returns a structured answer in the UI language: *What it means → Probable causes → What to check first* |
| **AI overview (multiple codes)** | When 2+ codes are present, a single overview explains how the codes may be related and gives an ordered check list |
| **VIN decoding** | Reads VIN from the car (mode 09) and decodes it via **NHTSA vPIC API** (make, model, year, engine); fills empty vehicle fields; "Refresh from VIN" button re-decodes and updates missing fields (sends VIN to NHTSA vPIC again) |
| **Reports** | Generates human-readable reports in **ES (for the customer) + RU (for the mechanic)** (`.txt` and `.pdf` with Arial for Cyrillic/Spanish glyphs) from saved visits |
| **Languages** | UI fully translated: **English, Russian, Spanish** |

---

## Installation & Running

### Prerequisites
- Python 3.11+ (tested on 3.14)
- Git (optional)

### Steps
```bash
# 1. Clone / open the project
cd ALTai

# 2. Create and activate a virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set the Windows environment variable OPENROUTER_API_KEY.
#    In PowerShell (run as your user, not admin):
#    [Environment]::SetEnvironmentVariable("OPENROUTER_API_KEY","your_key","User")
#    Then RESTART the terminal and VS Code so the new variable is picked up.
#    The app reads the key via os.getenv("OPENROUTER_API_KEY").
#    A .env file is ONLY used by translation scripts in scripts/
#    (they also need: pip install python-dotenv)

# 5. (For testing without a car) install and start the ELM327 emulator in a separate terminal.
#    It is a dev-only tool with its own license (CC BY-NC-SA 4.0).
pip install -r requirements-dev.txt
python -m elm -n 35000 -s car

# 6. Run the app
streamlit run app.py
```

### Windows shortcut
Double-click **`start.bat`** — it launches the emulator and the Streamlit app in two separate console windows.

## Demo mode

- **What it is**: run the app without sending any request to OpenRouter and without an API key. AI explanations are taken from prepared answers stored in `core/demo_responses.json`.
- **Enable in PowerShell**:
  ```powershell
  $env:ALTAI_DEMO="1"
  streamlit run app.py
  ```
- **Available codes**: P0171, P0172, P0300, P0301, P0420, P0117, P0118, P0217, P0442, P0562 — each in English, Russian and Spanish. For any other code a short “no prepared answer” message is shown in the UI language.
- **Multi‑code overview**: not available in demo mode; a placeholder sentence is displayed instead.
- **UI banner**: when `ALTAI_DEMO=1` a yellow warning banner appears at the top of the page (text from `t("demo_banner", lang)`).
- **Regenerate the prepared answers**:
  ```bash
  python -X utf8 scripts\gen_demo_responses.py          # all 10 codes × 3 languages
  python -X utf8 scripts\gen_demo_responses.py P0117 P0118   # only selected codes
  ```
  Requires `OPENROUTER_API_KEY` set and `ALTAI_DEMO` **not** set.

---

## Privacy & Data Flow

| Destination | What is sent | What is NOT sent |
|-------------|--------------|------------------|
| **OpenRouter (AI)** | DTC code, description, vehicle make/model/year, driver symptoms, live data (fuel trims, air data, O2 readings, freeze frame) | **VIN** |
| **NHTSA vPIC API** | VIN (17 chars) on decode and on "Refresh from VIN" | — |
| **Local only** | All history (`db/history.db`), saved reports (`reports/`) | — |

- The OpenRouter API key is stored in a **Windows User environment variable** (`OPENROUTER_API_KEY`), not in the repository. Do not put it on GitHub.
- VIN is only used locally for vehicle identification and sent to the public NHTSA vPIC service on decode and on "Refresh from VIN".

---

## Known Limitations

- **vPIC coverage**: European VINs often return minimal or no data (make/model/year may be empty).
- **AI advice is not a repair manual**: Explanations are generated by an LLM and can be incomplete or wrong. Always verify with a qualified mechanic and the manufacturer's service documentation.
- **Emulator-only testing**: The app has not been validated on a real vehicle with a physical ELM327 adapter.
- **PDF generation** uses `C:\Windows\Fonts\arial.ttf` — on non-Windows you may need to adjust the font path in `core/build_report.py:74`.

---

## Project Structure (key files)

```
ALTai/
├── app.py                 # Main Streamlit application
├── start.bat              # Windows launcher (emulator + app)
├── .gitignore
├── core/
│   ├── connect.py         # ELM327 connection (emulator + serial)
│   ├── read_dtc.py        # Stored codes (mode 03)
│   ├── read_pending.py    # Pending codes (mode 07)
│   ├── read_freeze.py     # Freeze frame (mode 02)
│   ├── read_vin.py        # VIN reading (mode 09)
│   ├── vin_decode.py      # NHTSA vPIC API decode
│   ├── clear_dtc.py       # Clear codes (mode 04)
│   ├── monitor_temp.py    # Coolant temperature
│   ├── monitor_voltage.py # System voltage
│   ├── monitor_rpm.py     # Engine RPM
│   ├── monitor_trims.py   # Fuel trims (STFT/LTFT)
│   ├── monitor_air.py     # Air data (MAP, MAF, throttle)
│   ├── monitor_o2.py      # Oxygen sensors
│   ├── ai_explain.py      # AI per-code + overview (OpenRouter)
│   ├── ai_feedback.py     # AI feedback (draft, not connected to the UI yet)
│   ├── save_report.py     # Save visit to reports/ + history DB
│   ├── build_report.py    # Generate .txt/.pdf reports (RU/ES)
│   ├── i18n.py            # Translations (EN/RU/ES)
│   ├── list_commands.py   # OBD command listing
│   ├── raw_exchange.py    # Low-level OBD exchange
│   └── demo_responses.json    # Prepared AI answers for demo mode
├── db/
│   ├── codes.db           # DTC database (~2066 SAE codes, tracked in git)
│   ├── history.db         # Vehicle & visit history (not in git)
│   ├── db_lookup.py       # Code lookup with translations
│   ├── history.py         # Vehicle/diagnostic CRUD + diff
│   ├── build_db.py        # Build codes.db from python-OBD's DTC table
│   ├── add_translations.py
│   ├── add_translation_columns.py
│   └── update_severity.py
├── scenarios/             # Test scenarios for the emulator
│   ├── SCENARIOS.txt
│   ├── scenario_healthy.py
│   ├── scenario_multi.py
│   ├── scenario_p0117.py
│   ├── scenario_p0118.py
│   ├── scenario_p0117_p0118.py
│   ├── scenario_p0171.py
│   ├── scenario_p0217_overheat.py
│   ├── scenario_p0300.py
│   ├── scenario_p0301.py
│   ├── scenario_p0420.py
│   ├── scenario_p0562_lowvolt.py
│   ├── scenario_pending.py
│   └── ... (more scenario files)
├── scripts/
│   ├── check_scenarios.py
│   ├── test_ai.py
│   ├── translate_codes.py
│   ├── translate_codes_or.py
│   └── gen_demo_responses.py
├── reports/               # Auto-created visit folders (not in git)
```

---

## License

ALTai is licensed under the **GNU General Public License v2.0 or later** (see `LICENSE`).

The DTC descriptions in `db/codes.db` come from the code table of [python-OBD](https://github.com/brendan-w/python-OBD) (GPL v2). The Russian and Spanish descriptions were machine-translated and may contain errors.

## Third-party software

| Component | License | How it is used |
|-----------|---------|----------------|
| python-OBD | GPL v2 | OBD-II communication, DTC table |
| Streamlit | Apache-2.0 | Web interface |
| pyserial | BSD | Serial ports |
| requests | Apache-2.0 | HTTP (OpenRouter, NHTSA vPIC) |
| fpdf2 | LGPL-3.0 | PDF reports |
| ELM327-emulator | CC BY-NC-SA 4.0 | Dev only (`requirements-dev.txt`), not included in this repository; the scenarios in `scenarios/` are written for it |

---

## Contributing

This project was built as a learning project and is shared as it is. If you would like to take it further, test it on real hardware, fix things or build on it, I would be very happy to see that. You are welcome to fork it, open issues or send pull requests. Good luck!

import os
import re
import requests


def fix_spacing(text: str) -> str:
    """
    Insert a space after . ! ? when a lowercase letter precedes
    and an uppercase letter follows.
    """
    # Latin lowercase, Cyrillic lowercase (including ё), Spanish lowercase
    # Latin uppercase, Cyrillic uppercase (including Ё), Spanish uppercase
    return re.sub(
        r'(?<=[a-zа-яёáéíóúñü])([.!?])(?=[A-ZА-ЯЁÁÉÍÓÚÑÜ])',
        r'\1 ',
        text
    )


def _demo_text(code: str, lang: str):
    """Load demo response from core/demo_responses.json. Returns string or None."""
    import json
    path = os.path.join(os.path.dirname(__file__), "demo_responses.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return None
    key = f"{code}_{lang}"
    return data.get(key)


def get_ai_explanation(code: str, description: str, lang: str, vehicle_info: str = "", symptoms: str = "", live_data: str = "") -> str:
    """
    Возвращает объяснение OBD2 кода ошибки простыми словами с практическими советами
    с использованием OpenRouter API.
    """
    if os.getenv("ALTAI_DEMO") == "1":
        text = _demo_text(code, lang)
        if text:
            return text
        # fallback per language
        if lang == "ru":
            return "Демо-режим: для этого кода нет готового ответа."
        elif lang == "es":
            return "Modo demo: no hay respuesta preparada para este código."
        else:
            return "Demo mode: no prepared answer for this code."
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        return "Ошибка: не задан OPENROUTER_API_KEY в переменных окружения."

    url = "https://openrouter.ai/api/v1/chat/completions"
    api_headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    # Language mapping for section headers and system message
    lang_to_name = {
        'ru': 'Russian',
        'en': 'English',
        'es': 'Spanish'
    }
    section_headers = {
        'ru': ("Что это значит", "Вероятные причины", "Что проверить первым"),
        'en': ("What it means", "Probable causes", "What to check first"),
        'es': ("Qué significa", "Causas probables", "Qué verificar primero")
    }

    # Get the section headers and verdict words for the target language, fallback to English
    lang_key = lang if lang in section_headers else 'en'
    h_what, h_causes, h_checks = section_headers[lang_key]

    # Build system message with rules and format
    system_msg = f"""You are an automotive OBD2 diagnostics expert.
Respond in {lang_to_name[lang_key]}.
Your response must not exceed 180 words.
Format your answer exactly as follows (each heading on its own line, section content on the next line, blank line between sections):
**{h_what}**
[text of what it means]

**{h_causes}**
[numbered list "1. 2. 3." or "1. 2. 3. 4." for P0301-P0312, each item on new line]

**{h_checks}**
[numbered list "1. 2. 3.", each item on new line, each check a specific action]

Rules:
- In the '{h_what}' section: exactly ONE sentence (a second sentence is allowed only when a 'Symptoms:' line is given). First, in simple words, describe what the phenomenon is (e.g., misfire: fuel not burning in cylinder), then stop. Do not describe consequences, risks or predictions. Never use phrases like 'can lead to', 'may cause', 'results in', 'if ignored'. Do not add any closing sentence. Never list symptoms of the code yourself: mention only what is written in the 'Symptoms:' line, and only when that line is given. Do not repeat the provided description.
  * For lean mixture (P0171, P0174) describe what lean means: too much air or too little fuel in the mixture. Do not describe consequences. Never mention lubrication or oil.
- In the '{h_causes}' section: list causes as a numbered list, each item on a new line, ordered by decreasing probability.
   * For P0301-P0312: exactly four items: spark plug, ignition coil, injector, compression of that cylinder.
   * For P0300: causes relate to multiple cylinders at once (random misfires): worn or fouled spark plugs, weak ignition coils, vacuum leak (unmetered air entering the intake), clogged injectors or low fuel pressure; list them ordered by decreasing probability.
   * For P0171 and P0174: vacuum leak: unmetered air entering the intake after the MAF sensor (Russian: «подсос воздуха во впуске», Spanish: «entrada de aire falso en la admisión»), MAF sensor, fuel pressure and injectors, oxygen sensor. Write the first cause exactly as this phrase in the answer language, never as "loss of air capacity".
   * For P0172 and P0175 (rich mixture): list the causes in this order: leaking or stuck-open fuel injectors, excessive fuel pressure (faulty fuel pressure regulator), dirty or faulty MAF sensor, clogged air filter. The first check must start with the verb "inspect" and cover the air filter and the MAF sensor; the other checks are comparing fuel trims at idle and at 2500 RPM, and measuring fuel pressure.
   * For P0117 and P0118: P0117 means low signal voltage (circuit shorted to ground or sensor shorted), so the engine control module reads a falsely hot engine; P0118 means high signal voltage (open circuit or failed sensor), so the module reads a falsely cold engine. Never say that P0117 means the engine runs cool, and never say that P0118 means overheating. Causes for P0117 (exactly three): 1. faulty coolant temperature sensor with an internal short, 2. short to ground in the sensor wiring, 3. damaged or corroded sensor connector. Causes for P0118 (exactly three): 1. faulty coolant temperature sensor with an internal open circuit, 2. open circuit or broken wire in the sensor wiring, 3. poor contact or corrosion in the sensor connector. Give exactly three causes for P0117 and P0118; do not invent a fourth and never write 'insufficient information.' Start every cause and every check with a capital letter and write them as natural sentences in the answer language. The last check for P0117 and P0118 must be a diagnostic action (for example, comparing the sensor reading with a known good sensor or a reference thermometer), not replacing the sensor. For P0117 and P0118 give exactly these three checks in this order: 1. inspect the sensor wiring and connector for damage, corrosion or loose contact; 2. measure the sensor resistance and compare it with the specification at a known temperature; 3. compare the sensor reading with a known good sensor or a reference thermometer. For P0117 and P0118 never mention coolant level, leaks, thermostat or the radiator fan: those belong to P0217.
* For P0420 the four causes: worn catalytic converter; engine misfires or a rich mixture that damaged the catalytic converter (in Russian write: пропуски зажигания или богатая смесь, из-за которых катализатор вышел из строя; in Spanish write: fallos de encendido o mezcla rica que dañaron el catalizador); faulty oxygen sensor; exhaust leak. No other causes.
   * For P0217 the four causes in this order: low coolant level with its cause (a leak) as ONE item, thermostat stuck closed, faulty radiator cooling fan, clogged radiator.
   * For P0562 the four causes in this order: faulty alternator, weak battery, poor ground connection (engine or body ground), worn or slipping alternator drive belt.
   * In the '{h_what}' section for P0117 say that the module reads a falsely hot engine, for P0118 a falsely cold engine. In Russian write exactly: for P0117 'Модуль считывает двигатель как ложно горячий', for P0118 'Модуль считывает двигатель как ложно холодный'. In Spanish write exactly: 'El módulo lee un motor falsamente caliente' / 'El módulo lee un motor falsamente frío'.
- In the '{h_checks}' section: list checks as a numbered list "1. 2. 3.", each on a new line. Checks must not simply repeat the causes; each check is a concrete action describing what to do and how.
   * For P0300 and P0301-P0312: the LAST check must be swapping the ignition coil and spark plug with a neighboring cylinder to see if the misfire follows.
   * For P0300: also include monitoring misfire counts per cylinder to identify which cylinder is affected.
   * For P0171 and P0174: inspect intake ducts for cracks; compare fuel trim at idle and at 2500 RPM. The first check must start with the verb "inspect" (Russian «Осмотреть», Spanish «Inspeccionar»), never with the word "check" (Russian «Проверить», Spanish «Verificar»).
   * For P0420: include comparing the signals of the oxygen sensors before and after the catalytic converter.
   * For P0217 the three checks, each starting with a verb: inspect coolant level and visible leaks as ONE item, check that the radiator cooling fan switches on, test thermostat operation.
   * For P0300: the first check must start with the verb "inspect", the monitoring of misfire counts comes after it.
- Do not make up information. If the data is insufficient to answer a section, state that clearly: «Информации недостаточно» (in Russian), «Insufficient information» (in English), «Información insuficiente» (in Spanish).
   * Never end list items with a period.
   * Checks are diagnostic actions (inspect, measure, test, compare); never tell the user to replace a part as a check.
   * For P0300 and P0301-P0312 the swap check (ignition coil and spark plug with a neighboring cylinder) is mandatory in every answer language.
   * Write 'hot' and 'cold' in normal lowercase letters, never in capitals.
- If a 'Symptoms:' line is given, take it into account: you MUST end the '{h_what}' section with one short sentence that reports what the driver says, starting with the phrase «Водитель сообщает» (Russian), «El conductor indica» (Spanish) or 'The driver reports' (English), written entirely in the answer language, and never presenting the symptom as an effect or consequence of the code, and use it to order the causes and checks, but never change the format, the number of list items or the word limit.
- If a 'Live data:' line is given, use the fuel trims, the air data (intake pressure MAP, mass air flow MAF, throttle position), the oxygen sensor readings and freeze frame values in it as facts to order the causes and checks (for example high positive fuel trims point to unmetered air or low fuel pressure); never add a new section, never change the format, the number of list items or the word limit, and never invent values or mention missing data when the line is absent.

Do not add any sections or information not requested.
Use only the provided code, description, vehicle (if a 'Vehicle:' line is given), symptoms (if a 'Symptoms:' line is given) and live data (if a 'Live data:' line is given); do not add external knowledge beyond general automotive OBD2 knowledge. If a vehicle is given, mention its typical weak points only when you are sure; never invent vehicle details."""

    if lang == "es":
        system_msg += chr(10) + 'Spanish wording: write "demasiado aire o muy poco combustible" for a lean mixture and "ajuste de combustible" for fuel trim, never the English word.'

    # Without symptoms, hide the symptom rule: the model copies its phrase
    if not (symptoms and symptoms.strip()):
        lines = system_msg.split(chr(10))
        system_msg = chr(10).join(x for x in lines if not x.startswith("- If a 'Symptoms:' line is given"))

    # User message with only code and description
    user_msg = f"Code: {code}\nDescription: {description}"
    if vehicle_info:
        user_msg += f"\nVehicle: {vehicle_info}"
    if symptoms and symptoms.strip():
        user_msg += f"\nSymptoms: {symptoms.strip()}"
    if live_data and live_data.strip():
        user_msg += f"\nLive data: {live_data.strip()}"

    data = {
        "model": "openai/gpt-4o-mini",
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg}
        ],
        "max_tokens": 800,
        "temperature": 0.3,
    }

    try:
        response = requests.post(url, headers=api_headers, json=data, timeout=20)
        response.raise_for_status()
        result = response.json()
        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
        return fix_spacing(content.strip())
    except requests.exceptions.HTTPError as e:
        http_status = e.response.status_code if e.response is not None else 0
        if http_status in (402, 429):
            limit_texts = {
                "ru": "AI сейчас недоступен: исчерпан лимит запросов или баланс. Попробуйте позже или пополните баланс.",
                "en": "AI is unavailable: request limit reached or balance is empty. Try again later or top up the balance.",
                "es": "La IA no está disponible: se alcanzó el límite de solicitudes o no hay saldo. Inténtelo más tarde o recargue el saldo.",
            }
            return limit_texts.get(lang_key, limit_texts["en"])
        return f"Ошибка при запросе к AI: {e}"
    except Exception as e:
        return f"Ошибка при запросе к AI: {e}"


def get_ai_overview(codes, lang: str, vehicle_info: str = "", symptoms: str = "", live_data: str = "") -> str:
    """
    Возвращает общий разбор нескольких кодов ошибок одной машины.
    """
    if os.getenv("ALTAI_DEMO") == "1":
        if lang == "ru":
            return "Демо-режим: общий разбор нескольких кодов недоступен, смотрите объяснения по каждому коду."
        elif lang == "es":
            return "Modo demo: el resumen de varios códigos no está disponible, consulte la explicación de cada código."
        else:
            return "Demo mode: the overview of several codes is not available, see the explanation of each code."
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        return "Ошибка: не задан OPENROUTER_API_KEY в переменных окружения."

    url = "https://openrouter.ai/api/v1/chat/completions"
    api_headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    # Section headers per language
    section_headers = {
        'en': ("How the codes may be related", "Suggested order of checks"),
        'ru': ("Как связаны коды", "В каком порядке проверять"),
        'es': ("Cómo pueden estar relacionados los códigos", "Orden sugerido de comprobaciones"),
    }
    lang_key = lang if lang in section_headers else 'en'
    h_related, h_checks = section_headers[lang_key]

    # Language name for system prompt
    lang_to_name = {
        'ru': 'Russian',
        'en': 'English',
        'es': 'Spanish'
    }

    # Build system message
    system_msg = f"""You are an automotive OBD2 diagnostics expert.
Respond in {lang_to_name[lang_key]}.
Your response must not exceed 180 words.
Format your answer exactly as follows (each heading on its own line, section content on the next line, blank line between sections):
**{h_related}**
[one or two sentences about whether the codes are related; describe the relationship only as a well-known OBD2 fact, e.g. P0300 is the generic form of P0301-P0312; P0171 and P0174 are two banks of the same issue; if codes appear unrelated, say so in one sentence]

**{h_checks}**
[numbered list up to 5 items, in the order to check; each check starts with a verb (inspect, measure, compare); a check is a diagnostic action, not a part replacement]

Rules:
- Do not add other sections.
- Do not write predictions ("if not addressed", "may cause damage").
- Do not write whether it is safe to drive.
- Do not invent values.
- Do not mention missing data.
- If P0420 or P0430 is among the codes together with misfire codes (P0300-P0312), say in the first section that the catalyst code can be the result of the misfires (a well-known cause), and put the check of the misfire cause before the catalyst check.
- If any of the codes P0300-P0312 is present, one item of the check list must be: swap the ignition coil and spark plug with a neighboring cylinder and see if the misfire follows.
- If a 'Live data:' line is given, use its values as facts to order the checks (for example high positive fuel trims point to unmetered air or low fuel pressure).
- Use only the provided codes, vehicle, symptoms and Live data."""

    if lang_key == "es":
        system_msg += chr(10) + 'Spanish wording: write "demasiado aire o muy poco combustible" for a lean mixture and "ajuste de combustible" for fuel trim, never the English words "trim" or "trims".'

    # Build user message
    user_msg = ""
    for code, desc in codes:
        user_msg += f"Code: {code} - {desc}\n"
    if vehicle_info:
        user_msg += f"Vehicle: {vehicle_info}\n"
    if symptoms and symptoms.strip():
        user_msg += f"Symptoms: {symptoms.strip()}\n"
    if live_data and live_data.strip():
        user_msg += f"Live data: {live_data.strip()}\n"

    data = {
        "model": "openai/gpt-4o-mini",
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg.strip()}
        ],
        "max_tokens": 800,
        "temperature": 0.3,
    }

    try:
        response = requests.post(url, headers=api_headers, json=data, timeout=20)
        response.raise_for_status()
        result = response.json()
        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
        return fix_spacing(content.strip())
    except requests.exceptions.HTTPError as e:
        http_status = e.response.status_code if e.response is not None else 0
        if http_status in (402, 429):
            limit_texts = {
                "ru": "AI сейчас недоступен: исчерпан лимит запросов или баланс. Попробуйте позже или пополните баланс.",
                "en": "AI is unavailable: request limit reached or balance is empty. Try again later or top up the balance.",
                "es": "La IA no está disponible: se alcanzó el límite de solicitudes o no hay saldo. Inténtelo más tarde o recargue el saldo.",
            }
            return limit_texts.get(lang_key, limit_texts["en"])
        return f"Ошибка при запросе к AI: {e}"
    except Exception as e:
        return f"Ошибка при запросе к AI: {e}"

import json
import os

from core.i18n import t
from db.db_lookup import get_code_info


def _format_item(item, lang):
    """Значение с единицей на нужном языке, число округляется до 1 знака."""
    unit = item["unit"]
    unit_text = t(f"unit_{unit}", lang)
    if unit_text == f"unit_{unit}":
        unit_text = unit
    value = item["value"]
    if isinstance(value, float):
        value = round(value, 1)
    return f"{value} {unit_text}".strip()


def _describe(code, fallback, lang):
    """Описание кода на языке отчёта из базы; если кода нет, берём из данных визита."""
    info = get_code_info(code, lang)
    return info[1] if info else fallback

def build_report(visit_dir, lang="ru"):
    """Строит report_<язык>.txt в папке визита из data.json.
    Возвращает путь к созданному файлу."""
    with open(os.path.join(visit_dir, "data.json"), encoding="utf-8") as f:
        data = json.load(f)

    none_line = f"  {t('report_none', lang)}"
    lines = [f"{t('report_title', lang)}, {data['created']}"]
    vin = data.get("vin")
    if vin:
        lines.append(f"{t('vin_label', lang)}: {vin}")
    lines.append("")
    lines += [f"{t('report_stored', lang)}:"]
    lines += [f"  {code} - {_describe(code, desc, lang)}" for code, desc in data["stored"]] or [none_line]
    lines += ["", f"{t('report_pending', lang)}:"]
    lines += [f"  {code} - {_describe(code, desc, lang)}" for code, desc in data["pending"]] or [none_line]
    lines += ["", f"{t('report_freeze', lang)}:"]
    lines += [
        f"  {t('fz_' + item['key'], lang)}: {_format_item(item, lang)}"
        for item in data["freeze"]
    ] or [none_line]

    path = os.path.join(visit_dir, f"report_{lang}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


def list_visits():
    """Имена папок визитов (с data.json), самые свежие первыми."""
    project_dir = os.path.dirname(os.path.dirname(__file__))
    reports_dir = os.path.join(project_dir, "reports")
    if not os.path.isdir(reports_dir):
        return []
    names = [
        name
        for name in os.listdir(reports_dir)
        if os.path.isfile(os.path.join(reports_dir, name, "data.json"))
    ]
    return sorted(names, reverse=True)


def report_to_pdf(text):
    """Превращает текст отчёта в PDF и возвращает его как байты.
    Шрифт Arial берётся из папки Windows (нужен для кириллицы и ñ, á)."""
    from fpdf import FPDF

    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("ArialWin", "", fname=r"C:\Windows\Fonts\arial.ttf")
    pdf.set_font("ArialWin", size=11)
    for line in text.split("\n"):
        if line:
            pdf.multi_cell(0, 6, line, new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.ln(6)
    return bytes(pdf.output())

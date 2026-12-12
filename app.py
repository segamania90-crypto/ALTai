import os; import time
import streamlit as st
st.set_page_config(page_title="ALTai", page_icon="🚗", layout="wide")

st.markdown("""
<style>
[data-testid="stBaseButton-secondary"] {
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 6px;
    padding: 0.5rem 1.1rem;
}
[data-testid="stBaseButton-secondary"] p {
    color: #F4F7FA;
    font-weight: 500;
}
[data-testid="stBaseButton-secondary"]:hover,
[data-testid="stBaseButton-secondary"]:focus,
[data-testid="stBaseButton-secondary"]:active {
    background: rgba(255, 122, 26, 0.12);
    border: 1px solid #FF7A1A;
}
[data-testid="stBaseButton-secondary"]:hover p,
[data-testid="stBaseButton-secondary"]:focus p,
[data-testid="stBaseButton-secondary"]:active p {
    color: #FF7A1A;
}
[data-testid="stAlertContainer"] {
    border-radius: 6px;
    border: 1px solid rgba(255, 255, 255, 0.14);
}
[data-testid="stMetric"] {
    background: #12385F;
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-left: 3px solid #FF7A1A;
    border-radius: 6px;
    padding: 0.7rem 0.9rem;
}
[data-testid="stMetricLabel"] p {
    color: #9DB6D0;
    font-size: 0.85rem;
}
[data-testid="stMetricValue"] {
    font-family: "Source Code Pro", ui-monospace, monospace;
    font-weight: 500;
}
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) {
    background: rgba(255, 122, 26, 0.10);
    border: 1px solid #FF7A1A;
}
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) {
    background: rgba(74, 222, 128, 0.10);
    border: 1px solid #4ADE80;
}
[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) {
    background: rgba(255, 92, 92, 0.10);
    border: 1px solid #FF5C5C;
}
</style>
""", unsafe_allow_html=True)

from core.connect import connect_to_car, list_serial_ports, EMULATOR
from core.read_dtc import read_dtc
from core.monitor_temp import get_coolant_temp
from core.monitor_voltage import get_voltage
from core.monitor_rpm import get_rpm
from core.i18n import LANGUAGES, t
from db.db_lookup import get_code_info
from core.read_pending import get_pending; from core.read_vin import get_vin
from core.clear_dtc import clear_dtc
from core.save_report import save_report
from core.build_report import build_report, list_visits, report_to_pdf
from core.read_freeze import get_freeze_frame
from core.monitor_trims import get_fuel_trims
from core.monitor_air import get_air_data
from core.monitor_o2 import get_o2_data
from core.ai_explain import get_ai_explanation, get_ai_overview

def live_data_text():
    parts = [st.session_state.get("live_trims", ""), st.session_state.get("live_air", ""), st.session_state.get("live_o2", ""), st.session_state.get("live_freeze", "")]
    return " | ".join(p for p in parts if p)

def ai_cache_key(code, lang):
    vehicle = st.session_state.get("vehicle_info", "")
    symptoms = st.session_state.get("symptoms_input", "").strip()
    live = live_data_text()
    return f"ai_explanation_{code}_{lang}_{abs(hash((vehicle, symptoms, live)))}"

def ai_overview_cache_key(codes, lang):
    vehicle = st.session_state.get("vehicle_info", "")
    symptoms = st.session_state.get("symptoms_input", "").strip()
    live = live_data_text()
    code_list = ",".join(c for c, _ in codes)
    return f"ai_overview_{code_list}_{lang}_{abs(hash((vehicle, symptoms, live)))}"

def format_value(q, lang):
    if q is None:
        return "—"
    unit = str(q.units)
    unit_text = t(f"unit_{unit}", lang)
    if unit_text == f"unit_{unit}":
        unit_text = unit
    digits = 2 if unit == "volt" else 1
    return f"{round(q.magnitude, digits)} {unit_text}"

def render_codes(codes, lang, key_suffix="", cards_only=False):
    rows = []
    for code, description in codes:
        info = get_code_info(code, lang)
        if info:
            rows.append({
                t("col_code", lang): code,
                t("col_description", lang): info[1],
            })
        else:
            rows.append({
                t("col_code", lang): code,
                t("col_description", lang): description or t("unknown_desc", lang),
            })
    from html import escape
    for row in rows:
        code_text = escape(str(row[t("col_code", lang)]))
        desc_text = escape(str(row[t("col_description", lang)]))
        st.markdown(f'''<div style="background:#12385F;border:1px solid rgba(255,255,255,0.10);border-left:3px solid #FF7A1A;border-radius:6px;padding:0.6rem 0.9rem;margin-bottom:0.5rem"><div style="font-family:'Source Code Pro',ui-monospace,monospace;font-size:1.4rem;font-weight:500;color:#FF7A1A">{code_text}</div><div>{desc_text}</div></div>''', unsafe_allow_html=True)

    if cards_only:
        return
    render_ai(codes, lang, key_suffix)


def render_ai(codes, lang, key_suffix=""):

    # AI explanation buttons
    st.subheader(t("ai_explanation_header", lang) if t("ai_explanation_header", lang) != f"ai_explanation_header_{lang}" else "AI объяснения")
    if st.button(t("ai_btn_label", lang), key="ai_btn_all" + key_suffix):
        with st.spinner(t("ai_loading", lang)):
            for code, description in codes:
                if ai_cache_key(code, lang) not in st.session_state:
                    info = get_code_info(code, lang)
                    desc = info[1] if info else (description or t("unknown_desc", lang))
                    try:
                        explanation = get_ai_explanation(code, desc, lang, st.session_state.get("vehicle_info", ""), st.session_state.get("symptoms_input", ""), live_data_text())
                    except Exception as e:
                        st.error(t("ai_error", lang, e=e))
                        break
                    st.session_state[ai_cache_key(code, lang)] = explanation

    # AI Overview button (only when 2+ codes)
    if len(codes) >= 2:
        if st.button(t("ai_overview_btn", lang), key="ai_overview_btn" + key_suffix):
            with st.spinner(t("ai_loading", lang)):
                if ai_overview_cache_key(codes, lang) not in st.session_state:
                    # Build codes_with_desc with descriptions from get_code_info
                    codes_with_desc = []
                    for code, description in codes:
                        info = get_code_info(code, lang)
                        desc = info[1] if info else (description or t("unknown_desc", lang))
                        codes_with_desc.append((code, desc))
                    try:
                        overview = get_ai_overview(
                            codes_with_desc,
                            lang,
                            st.session_state.get("vehicle_info", ""),
                            st.session_state.get("symptoms_input", ""),
                            live_data_text()
                        )
                    except Exception as e:
                        st.error(t("ai_error", lang, e=e))
                    else:
                        st.session_state[ai_overview_cache_key(codes, lang)] = overview
        overview = st.session_state.get(ai_overview_cache_key(codes, lang))
        if overview:
            st.write(f"**{t('ai_overview_header', lang, codes=', '.join(c for c, _ in codes))}**")
            st.write(overview.replace("\n", "\n\n"))

    for code, description in codes:
        explanation = st.session_state.get(ai_cache_key(code, lang))
        if explanation:
            title = t("ai_explanation_header", lang)
            for_code = t("ai_for_code", lang)
            with st.expander(f"{title} {for_code} {code}", expanded=(len(codes) == 1)):
                st.write(explanation.replace("\n", "\n\n"))


lang = st.sidebar.selectbox(t("language_label", st.session_state.get("lang", "en")), options=list(LANGUAGES), format_func=lambda k: LANGUAGES[k], key="lang")

st.title("ALTai")
st.markdown('<div style="font-size:1.15rem;color:#9DB6D0;margin:-0.5rem 0 1rem 0">OBD-II diagnostics · <span style="color:#FF7A1A;font-weight:500">ELM327</span></div>', unsafe_allow_html=True)
if os.getenv("ALTAI_DEMO") == "1":
    st.warning(t("demo_banner", lang))

with st.sidebar:
    st.subheader(t("connection_header", lang)); port = st.selectbox(t("port_label", lang), options=[EMULATOR] + list_serial_ports(), format_func=lambda p: t("port_emulator", lang) if p == EMULATOR else p)

    if st.button(t("connect_btn", lang)):
        existing = st.session_state.get("connection")
        if existing is not None and existing.is_connected():
            st.info(t("connect_already", lang))
        else:
            connection, reason = connect_to_car(port)
            if connection:
                st.session_state["connection"] = connection
                st.session_state.pop("live_trims", None)
                st.session_state.pop("live_freeze", None)
                st.session_state.pop("live_air", None)
                st.session_state.pop("live_o2", None)
                st.session_state.pop("shown_temp", None)
                st.session_state.pop("shown_voltage", None)
                st.session_state.pop("shown_rpm", None)
                st.session_state.pop("shown_trims", None)
                st.session_state.pop("shown_air", None)
                st.session_state.pop("shown_o2", None)
            else:
                st.error(t("connect_fail_" + reason, lang))

    if "connection" in st.session_state:
        st.markdown(f'<div style="padding:0.6rem 0.9rem;margin-bottom:0.75rem;border-radius:6px;background:rgba(74,222,128,0.10);border:1px solid #4ADE80;color:#4ADE80;font-weight:500">{t("status_connected", lang)}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div style="padding:0.6rem 0.9rem;margin-bottom:0.75rem;border-radius:6px;background:rgba(255,122,26,0.10);border:1px solid #FF7A1A;color:#FF7A1A;font-weight:500">{t("status_disconnected", lang)}</div>', unsafe_allow_html=True)

    if st.button(t("read_vin_btn", lang)):
        if "connection" in st.session_state:
            vin = get_vin(st.session_state["connection"])
            if vin:
                st.session_state["vin"] = vin
                from core.vin_decode import decode_vin
                from db.history import get_vehicle_by_vin, add_or_update_vehicle
                decoded = decode_vin(vin)
                if decoded is None or not any(decoded.values()):
                    st.warning(t("vin_decode_failed", lang))
                else:
                    existing = get_vehicle_by_vin(vin) or {}
                    new_fields = {k: v for k, v in decoded.items() if v and not existing.get(k)}
                    if "year" in new_fields:
                        try:
                            new_fields["year"] = int(new_fields["year"])
                        except ValueError:
                            del new_fields["year"]
                    if new_fields:
                        add_or_update_vehicle(vin=vin, **new_fields)
                        st.success(t("vin_decoded_saved", lang, info=" ".join(str(v) for v in new_fields.values())))
                    else:
                        st.info(t("vin_decoded_nothing_new", lang))
                st.caption(t("vin_label", lang))
                st.code(vin, language=None)
            else:
                st.info(t("no_vin", lang))
        else:
            st.warning(t("connect_first", lang))
    elif "vin" in st.session_state and st.session_state["vin"]:
        st.caption(t("vin_label", lang))
        st.code(st.session_state["vin"], language=None)

tab_errors, tab_live, tab_car, tab_service = st.tabs([t("tab_errors", lang), t("tab_live", lang), t("tab_car", lang), t("tab_service", lang)])
with tab_car:
    if st.session_state.get("vin"):
        from db.history import (
            get_vehicle_by_vin,
            get_diagnostics_for_vehicle,
            diff_diagnostics,
            add_or_update_vehicle,
        )

        current_vin = st.session_state["vin"]
        vehicle = get_vehicle_by_vin(current_vin)
        if vehicle:
            st.session_state["vehicle_info"] = f"{vehicle['make'] or ''} {vehicle['model'] or ''} {vehicle['year'] or ''}".strip()
        else:
            st.session_state["vehicle_info"] = ""

        with st.expander(t("history_header", lang), expanded=True):
            if vehicle:
                car_label = f"{vehicle['make'] or ''} {vehicle['model'] or ''}".strip() or current_vin
                st.success(t("vehicle_found", lang, vehicle=car_label))
                col_v1, col_v2, col_v3 = st.columns(3)
                with col_v1:
                    st.write(f"**{t('plate_label', lang)}:** {vehicle['plate'] or '—'}")
                with col_v2:
                    st.write(f"**{t('mileage_label', lang)}:** {vehicle['mileage'] or '—'}")
                with col_v3:
                    diags = get_diagnostics_for_vehicle(vehicle["id"])
                    st.write(f"**{t('visits_count', lang, count=len(diags))}**")
                vdata = dict(vehicle)
                year_engine = [f"**{t('vehicle_year_label', lang)}:** {vdata.get('year')}" if vdata.get('year') else None, f"**{t('vehicle_engine_label', lang)}:** {vdata.get('engine')}" if vdata.get('engine') else None]
                year_engine = [x for x in year_engine if x]
                if year_engine:
                    st.write("   ".join(year_engine))
                refresh_msg = st.session_state.pop("vin_refresh_msg", None)
                if refresh_msg:
                    st.success(refresh_msg)
                if st.button(t("refresh_vin_btn", lang), key="refresh_vin_btn"):
                    from core.vin_decode import decode_vin
                    decoded = decode_vin(current_vin)
                    if decoded is None or not any(decoded.values()):
                        st.warning(t("vin_decode_failed", lang))
                    else:
                        new_fields = {k: v for k, v in decoded.items() if v and not vdata.get(k)}
                        if "year" in new_fields:
                            try:
                                new_fields["year"] = int(new_fields["year"])
                            except ValueError:
                                del new_fields["year"]
                        if new_fields:
                            add_or_update_vehicle(vin=current_vin, **new_fields)
                            st.session_state["vin_refresh_msg"] = t("vin_decoded_saved", lang, info=" ".join(str(v) for v in new_fields.values()))
                            st.rerun()
                        else:
                            st.info(t("vin_decoded_nothing_new", lang))

                with st.form("edit_vehicle_form"):
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        new_make = st.text_input(t("make_model_label", lang).split("/")[0].strip(), value=vehicle["make"] or "")
                    with c2:
                        new_model = st.text_input(t("make_model_label", lang).split("/")[1].strip() if "/" in t("make_model_label", lang) else "Model", value=vehicle["model"] or "")
                    with c3:
                        new_plate = st.text_input(t("plate_label", lang), value=vehicle["plate"] or "")
                    if st.form_submit_button(t("save_vehicle_btn", lang)):
                        add_or_update_vehicle(vin=current_vin, make=new_make, model=new_model, plate=new_plate)
                        st.rerun()

                if len(diags) >= 2:
                    latest = diags[0]
                    prev = diags[1]
                    diff = diff_diagnostics(prev, latest)
                    st.subheader(t("history_diff_header", lang))
                    has_diff = False
                    if diff["resolved"]:
                        st.success(t("diff_resolved", lang, codes=", ".join(diff["resolved"])))
                        has_diff = True
                    if diff["new"]:
                        st.error(t("diff_new", lang, codes=", ".join(diff["new"])))
                        has_diff = True
                    if diff["persistent"]:
                        st.warning(t("diff_persistent", lang, codes=", ".join(diff["persistent"])))
                        has_diff = True
                    if not has_diff:
                        st.info(t("diff_no_changes", lang))

                if diags:
                    st.write(f"**{t('history_header', lang)}:**")
                    history_rows = []
                    for d in diags:
                        codes_str = ", ".join([c[0] for c in d["stored_codes"]]) if d["stored_codes"] else "—"
                        history_rows.append({
                            t("col_date", lang): d["created_at"],
                            t("mileage_label", lang): d["mileage"] or "—",
                            t("report_stored", lang): codes_str,
                            t("symptoms_label", lang): d["symptoms"] or "—",
                        })
                    st.dataframe(history_rows, hide_index=True)
            else:
                st.info(t("vehicle_new", lang))
                with st.form("new_vehicle_form"):
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        in_make = st.text_input(t("make_model_label", lang).split("/")[0].strip())
                    with c2:
                        in_model = st.text_input(t("make_model_label", lang).split("/")[1].strip() if "/" in t("make_model_label", lang) else "Model")
                    with c3:
                        in_plate = st.text_input(t("plate_label", lang))
                    if st.form_submit_button(t("save_vehicle_btn", lang)):
                        add_or_update_vehicle(vin=current_vin, make=in_make, model=in_model, plate=in_plate)
                        st.rerun()
    else:
        st.info(t("vehicle_tab_hint", lang))
with tab_errors:
        col_b1, col_b2, col_b3 = st.columns(3)
        read_clicked = col_b1.button(t("read_errors_btn", lang))
        pending_clicked = col_b2.button(t("read_pending_btn", lang))
        freeze_clicked = col_b3.button(t("freeze_btn", lang))

        if read_clicked:
            if "connection" in st.session_state:
                st.session_state["last_codes"] = read_dtc(st.session_state["connection"])
                st.session_state["codes_read"] = True
            else:
                st.warning(t("connect_first", lang))

        left_col, right_col = st.columns(2)

        with left_col:
            st.subheader(t("read_errors_header", lang))
            if st.session_state.get("codes_read"):
                codes = st.session_state.get("last_codes")
                if codes:
                    render_codes(codes, lang, cards_only=True)
                else:
                    st.info(t("no_codes", lang))

        with right_col:
            if st.session_state.get("codes_read") and st.session_state.get("last_codes"):
                render_ai(st.session_state["last_codes"], lang)
            if pending_clicked:
                st.subheader(t("read_pending_header", lang))
                if "connection" in st.session_state:
                    pending_codes = get_pending(st.session_state["connection"])
                    if pending_codes:
                        render_codes(pending_codes, lang, key_suffix="_pending", cards_only=True)
                    else:
                        st.info(t("no_pending", lang))
                else:
                    st.warning(t("connect_first", lang))

            if freeze_clicked:
                st.subheader(t("freeze_header", lang))
                if "connection" in st.session_state:
                    frame = get_freeze_frame(st.session_state["connection"])
                    if frame:
                        st.session_state["live_freeze"] = "; ".join(f"{name}: {value}" for name, value in frame)
                        for name, value in frame:
                            st.write(f"**{t('fz_' + name, lang)}:** {format_value(value, lang)}")
                    else:
                        st.info(t("no_freeze", lang))
                else:
                    st.warning(t("connect_first", lang))

        with st.expander(t("check_header", lang), expanded=False):
            code_input = st.text_input(t("code_input_label", lang), key="code_input")

            if st.button(t("check_btn", lang)):
                st.session_state["checked_code"] = code_input.strip().upper()

            checked_code = st.session_state.get("checked_code")
            if checked_code == "":
                st.error(t("code_not_found", lang))
            elif checked_code:
                description = None
                result = get_code_info(checked_code, lang)
                if result:
                    code, description, category, severity, can_drive, source = result
                    st.write(f"**{t('field_code', lang)}**", code)
                    st.write(f"**{t('field_description', lang)}**", description)
                    st.write(f"**{t('field_category', lang)}**", t("cat_" + str(category), lang) if t("cat_" + str(category), lang) != "cat_" + str(category) else category)
                else:
                    st.error(t("code_not_found", lang))
                # AI explanation button
                desc_to_use = description if description is not None else t("unknown_desc", lang)
                button_label = t("ai_btn_label", lang)
                button_key = f"ai_check_btn_{checked_code}"
                if st.button(button_label, key=button_key):
                    if ai_cache_key(checked_code, lang) not in st.session_state:
                        with st.spinner(t("ai_loading", lang)):
                            try:
                                explanation = get_ai_explanation(checked_code, desc_to_use, lang, st.session_state.get("vehicle_info", ""), st.session_state.get("symptoms_input", ""), live_data_text())
                            except Exception as e:
                                st.error(t("ai_error", lang, e=e))
                            else:
                                st.session_state[ai_cache_key(checked_code, lang)] = explanation
                explanation = st.session_state.get(ai_cache_key(checked_code, lang))
                if explanation:
                    title = t("ai_explanation_header", lang)
                    for_code = t("ai_for_code", lang)
                    st.markdown(f"**{title}** {for_code} {checked_code}:")
                    st.write(explanation.replace("\n", "\n\n"))

with tab_live:
    st.subheader(t("live_data_header", lang))

    cols1 = st.columns(3)
    with cols1[0]:
        if st.button(t("read_temp_btn", lang)):
            if "connection" in st.session_state:
                temp = get_coolant_temp(st.session_state["connection"])
                st.session_state["shown_temp"] = temp
            else:
                st.warning(t("connect_first", lang))
        if "shown_temp" in st.session_state:
            st.metric(t("temp_label", lang), format_value(st.session_state["shown_temp"], lang))

    with cols1[1]:
        if st.button(t("read_voltage_btn", lang)):
            if "connection" in st.session_state:
                voltage = get_voltage(st.session_state["connection"])
                st.session_state["shown_voltage"] = voltage
            else:
                st.warning(t("connect_first", lang))
        if "shown_voltage" in st.session_state:
            st.metric(t("voltage_label", lang), format_value(st.session_state["shown_voltage"], lang))

    with cols1[2]:
        if st.button(t("read_rpm_btn", lang)):
            if "connection" in st.session_state:
                rpm = get_rpm(st.session_state["connection"])
                st.session_state["shown_rpm"] = rpm
            else:
                st.warning(t("connect_first", lang))
        if "shown_rpm" in st.session_state:
            st.metric(t("rpm_label", lang), format_value(st.session_state["shown_rpm"], lang))

    cols2 = st.columns(3)
    with cols2[0]:
        if st.button(t("read_trims_btn", lang)):
            if "connection" in st.session_state:
                stft, ltft = get_fuel_trims(st.session_state["connection"])
                st.session_state["live_trims"] = f"Short fuel trim: {stft}; Long fuel trim: {ltft}"
                st.session_state["shown_trims"] = (stft, ltft)
            else:
                st.warning(t("connect_first", lang))
        if "shown_trims" in st.session_state:
            s_stft, s_ltft = st.session_state["shown_trims"]
            st.metric(t("stft_label", lang), format_value(s_stft, lang))
            st.metric(t("ltft_label", lang), format_value(s_ltft, lang))

    with cols2[1]:
        if st.button(t("read_air_btn", lang)):
            if "connection" in st.session_state:
                map_v, maf_v, thr_v = get_air_data(st.session_state["connection"])
                air_parts = [f"{n}: {v}" for n, v in (("Intake pressure (MAP)", map_v), ("Mass air flow (MAF)", maf_v), ("Throttle position", thr_v)) if v is not None]
                if air_parts:
                    st.session_state["live_air"] = "; ".join(air_parts)
                else:
                    st.session_state.pop("live_air", None)
                st.session_state["shown_air"] = (map_v, maf_v, thr_v)
            else:
                st.warning(t("connect_first", lang))
        if "shown_air" in st.session_state:
            s_map, s_maf, s_thr = st.session_state["shown_air"]
            st.metric(t("map_label", lang), format_value(s_map, lang))
            st.metric(t("maf_label", lang), format_value(s_maf, lang))
            st.metric(t("throttle_label", lang), format_value(s_thr, lang))

    with cols2[2]:
        if st.button(t("read_o2_btn", lang)):
            if "connection" in st.session_state:
                o2_b1s2, o2_wr_v, o2_wr_i = get_o2_data(st.session_state["connection"])
                o2_parts = [f"{n}: {v}" for n, v in (("O2 B1S2", o2_b1s2), ("Wideband voltage", o2_wr_v), ("Wideband current", o2_wr_i)) if v is not None]
                if o2_parts:
                    st.session_state["live_o2"] = "; ".join(o2_parts)
                else:
                    st.session_state.pop("live_o2", None)
                st.session_state["shown_o2"] = (o2_b1s2, o2_wr_v, o2_wr_i)
            else:
                st.warning(t("connect_first", lang))
        if "shown_o2" in st.session_state:
            s_o2, s_wv, s_wi = st.session_state["shown_o2"]
            st.metric(t("o2_b1s2_label", lang), format_value(s_o2, lang))
            st.metric(t("o2_wr_v_label", lang), format_value(s_wv, lang))
            st.metric(t("o2_wr_i_label", lang), format_value(s_wi, lang))

    st.subheader(t("chart_header", lang))
    chart_metric = st.selectbox(
        t("chart_metric_label", lang),
        options=["rpm", "temp", "voltage"],
        format_func=lambda m: t("chart_metric_" + m, lang),
    )
    if st.button(t("chart_start_btn", lang)):
        if "connection" in st.session_state:
            conn = st.session_state["connection"]
            readers = {"rpm": get_rpm, "temp": get_coolant_temp, "voltage": get_voltage}
            values = []
            chart_area = st.empty()
            for _ in range(30):
                q = readers[chart_metric](conn)
                if q is not None:
                    values.append(q.magnitude)
                    chart_area.line_chart(values)
                time.sleep(1)
            if not values:
                st.info(t("chart_no_data", lang))
        else:
            st.warning(t("connect_first", lang))

with tab_service:
    st.subheader(t("clear_header", lang))
    st.warning(t("clear_warning", lang))
    col_m, col_s = st.columns(2)
    with col_m:
        mileage_input = st.number_input(t("mileage_label", lang), min_value=0, step=1000, value=0)
    with col_s:
        symptoms_input = st.text_input(t("symptoms_label", lang), key="symptoms_input")

    def add_symptom(phrase):
        current = st.session_state.get("symptoms_input", "").strip()
        parts = [p.strip() for p in current.split(",") if p.strip()]
        if phrase not in parts:
            parts.append(phrase)
        st.session_state["symptoms_input"] = ", ".join(parts)

    chip_keys = ("cold", "idle", "accel", "hot", "refuel")
    chip_cols = st.columns(3)
    for i, key in enumerate(chip_keys):
        with chip_cols[i % 3]:
            phrase = t("symptom_chip_" + key, lang)
            st.button(phrase, key="chip_" + key, on_click=add_symptom, args=(phrase,))

    confirm_clear = st.checkbox(t("clear_confirm", lang))

    if st.button(t("clear_btn", lang), disabled=not confirm_clear):
        if "connection" in st.session_state:
            conn = st.session_state["connection"]
            stored = read_dtc(conn)
            pending = get_pending(conn)
            freeze = get_freeze_frame(conn)
            vin = st.session_state.get("vin")
            if not vin:
                vin = get_vin(conn)
                if vin:
                    st.session_state["vin"] = vin
            report_path = save_report(
                stored,
                pending,
                freeze,
                vin=vin,
                mileage=mileage_input if mileage_input > 0 else None,
                symptoms=symptoms_input if symptoms_input else None,
            )
            st.info(t("report_saved", lang, path=report_path))
            if clear_dtc(conn):
                st.success(t("clear_ok", lang))
            else:
                st.error(t("clear_fail", lang))
        else:
            st.warning(t("connect_first", lang))

    st.subheader(t("make_report_header", lang))
    visits = list_visits()
    if visits:
        visit = st.selectbox(t("report_visit_label", lang), options=visits)
        if st.button(t("make_report_btn", lang)):
            for report_lang in ("es", "ru"):
                path = build_report(os.path.join("reports", visit), report_lang)
                with open(path, encoding="utf-8") as f:
                    report_text = f.read()
                st.success(t("report_created", lang, path=path))
                st.write(f"**{LANGUAGES[report_lang]}**")
                st.text(report_text)
                st.download_button(
                    f"{t('download_report_btn', lang)} ({report_lang.upper()})",
                    data=report_text,
                    file_name=f"altai_{visit}_{report_lang}.txt",
                    mime="text/plain",
                    key=f"txt_{report_lang}",
                )
                st.download_button(
                    f"{t('download_pdf_btn', lang)} ({report_lang.upper()})",
                    data=report_to_pdf(report_text),
                    file_name=f"altai_{visit}_{report_lang}.pdf",
                    mime="application/pdf",
                    key=f"pdf_{report_lang}",
                )
    else:
        st.info(t("no_visits", lang))

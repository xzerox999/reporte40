# -*- coding: utf-8 -*-
"""
Módulo de Fusión Parcial (Merge) por Establecimientos — Sistema Reporte 40
==========================================================================
Permite incorporar un Excel parcial (ej. 1 o 2 IPRESS como RONDOCAN y
SAN SEBASTIAN) sobre la base de datos existente SIN borrar las demás IPRESS,
ni los meses anteriores, ni las contraseñas, ni citas/triajes SIHCE.

Siempre crea una copia de respaldo automática en data/backups/ antes de
modificar cualquier archivo.

Autor: hecho por xzerox99
"""

import argparse
import csv
import json
import os
import re
import shutil
import sys
from collections import defaultdict
from datetime import datetime

import openpyxl

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "scripts"))

try:
    from actualizar_diario import subir_a_google_sheets, MONTH_KEY_TO_NAME
except Exception:
    subir_a_google_sheets = None
    MONTH_KEY_TO_NAME = {
        "ENE": "enero", "FEB": "febrero", "MAR": "marzo", "ABR": "abril",
        "MAY": "mayo", "JUN": "junio", "JUL": "julio", "AGO": "agosto",
        "SET": "setiembre", "OCT": "octubre", "NOV": "noviembre", "DIC": "diciembre",
    }

MESES_ORDEN = ["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SET", "OCT", "NOV", "DIC"]

MONTH_NAME_MAP = {
    "enero": "ENE", "febrero": "FEB", "marzo": "MAR", "abril": "ABR",
    "mayo": "MAY", "junio": "JUN", "julio": "JUL", "agosto": "AGO",
    "setiembre": "SET", "septiembre": "SET", "octubre": "OCT",
    "noviembre": "NOV", "diciembre": "DIC",
}


def to_int(val):
    if val is None or val == "":
        return 0
    try:
        return int(round(float(val)))
    except (ValueError, TypeError):
        return 0


def find_dni_key(raw_dni, target_map):
    """Busca un DNI en un diccionario respetando ceros a la izquierda."""
    s = str(raw_dni or "").strip().replace(".0", "")
    if not s:
        return None
    if s in target_map:
        return s
    if len(s) <= 8:
        pad8 = s.zfill(8)
        if pad8 in target_map:
            return pad8
    stripped = s.lstrip("0")
    if stripped in target_map:
        return stripped
    for k in target_map.keys():
        ks = str(k).strip()
        if ks.lstrip("0") == stripped and stripped != "":
            return k
    return s.zfill(8) if len(s) < 8 and s.isdigit() else s


def crear_respaldo(data_dir):
    """Crea una copia de seguridad con marca de tiempo antes de modificar nada."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = os.path.join(data_dir, "backups", f"backup_{ts}")
    os.makedirs(backup_dir, exist_ok=True)
    copied = []
    for fname in ("demo_data.json", "demo_data.js", "DATA_DIARIO.csv", "DATA_ATD_ATC.csv", "DATA_APP.csv"):
        src = os.path.join(data_dir, fname)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(backup_dir, fname))
            copied.append(fname)
    return backup_dir, copied


def parse_atd_atc_sheet(wb):
    """Extrae registros mensuales ATD/ATC por (dni, establecimiento)."""
    sheet_name = next((n for n in wb.sheetnames if re.search(r"ipress.*mes|atd|atc", n, re.I)), None)
    if not sheet_name:
        return []

    ws = wb[sheet_name]
    rows = list(ws.iter_rows(values_only=True))
    header_mes_row = None
    data_start = 0

    for idx, r in enumerate(rows[:15]):
        row_str = " ".join(str(c or "") for c in r).upper()
        if "ENE" in row_str and "FEB" in row_str:
            header_mes_row = r
        if "NUMERO_DOCUMENTO" in row_str or ("ESTABLECIMIENTO" in row_str and "PERSONAL" in row_str):
            data_start = idx + 1
            break

    if data_start == 0:
        return []

    # Mapear columnas de meses
    month_cols = []
    if header_mes_row:
        for col_idx, cell in enumerate(header_mes_row):
            c_up = str(cell or "").strip().upper()
            if c_up in MESES_ORDEN:
                month_cols.append((c_up, col_idx, col_idx + 1))
    if not month_cols:
        for i, m_key in enumerate(MESES_ORDEN[:11]):
            month_cols.append((m_key, 3 + i * 2, 4 + i * 2))

    extracted = []
    for r in rows[data_start:]:
        if not r or len(r) < 3:
            continue
        estab = str(r[0] or "").strip()
        dni = str(r[1] or "").strip().replace(".0", "")
        nombre = str(r[2] or "").strip()
        if not estab or not dni or not nombre:
            continue
        if re.search(r"total", estab, re.I) or re.search(r"total", dni, re.I) or not dni.isdigit():
            continue

        meses_dict = {m: {"atc": 0, "atd": 0} for m in MESES_ORDEN}
        for m_key, atc_col, atd_col in month_cols:
            atc = to_int(r[atc_col]) if atc_col < len(r) else 0
            atd = to_int(r[atd_col]) if atd_col < len(r) else 0
            meses_dict[m_key] = {"atc": atc, "atd": atd}

        tot_atc = sum(v["atc"] for v in meses_dict.values())
        tot_atd = sum(v["atd"] for v in meses_dict.values())
        extracted.append({
            "estab": estab,
            "dni": dni,
            "nombre": nombre,
            "meses": meses_dict,
            "total_atc": tot_atc,
            "total_atd": tot_atd,
        })
    return extracted


def parse_app_sheet(wb):
    """Extrae registros mensuales APP por (dni, establecimiento)."""
    sheet_name = next((n for n in wb.sheetnames if re.search(r"app", n, re.I)), None)
    if not sheet_name:
        return []

    ws = wb[sheet_name]
    rows = list(ws.iter_rows(values_only=True))
    header_row = None
    data_start = 0

    for idx, r in enumerate(rows[:15]):
        row_str = " ".join(str(c or "") for c in r).upper()
        if "NUMERO_DOCUMENTO" in row_str or ("MICRORED" in row_str and "PERSONAL" in row_str):
            header_row = r
            data_start = idx + 1
            break

    if data_start == 0 or not header_row:
        return []

    month_cols = []
    for col_idx, cell in enumerate(header_row):
        c_low = str(cell or "").strip().lower()
        if c_low in MONTH_NAME_MAP:
            month_cols.append((MONTH_NAME_MAP[c_low], col_idx))

    extracted = []
    for r in rows[data_start:]:
        if not r or len(r) < 4:
            continue
        microred = str(r[0] or "").strip()
        estab = str(r[1] or "").strip()
        dni = str(r[2] or "").strip().replace(".0", "")
        nombre = str(r[3] or "").strip()
        if not estab or not dni or not nombre:
            continue
        if re.search(r"total", estab, re.I) or re.search(r"total", microred, re.I) or not dni.isdigit():
            continue

        meses_dict = {m: 0 for m in MESES_ORDEN}
        for m_key, col_idx in month_cols:
            meses_dict[m_key] = to_int(r[col_idx]) if col_idx < len(r) else 0

        extracted.append({
            "microred": microred,
            "estab": estab,
            "dni": dni,
            "nombre": nombre,
            "meses": meses_dict,
            "total": sum(meses_dict.values()),
        })
    return extracted


def parse_diario_sheet(wb):
    """
    Extrae bloques diarios de 'ipress personal x dia'.
    Soporta tanto bloques con fila 'mes | <nombre>' como exportaciones
    de un solo mes con 'Período: Mes: <Mes> <Año>' en la fila 2.
    """
    sheet_name = next((n for n in wb.sheetnames if re.search(r"personal.*dia", n, re.I)), None)
    if not sheet_name:
        return {}

    ws = wb[sheet_name]
    bloques = {}
    current_m_key = None
    header_days = None
    day_cols = []

    for r_raw in ws.iter_rows(values_only=True):
        if not r_raw or not any(r_raw):
            continue

        c0 = str(r_raw[0] or "").strip()
        c1 = str(r_raw[1] or "").strip() if len(r_raw) > 1 else ""

        # Formato A: Fila 2 con "Período: Mes: Noviembre 2026"
        m_period = re.search(r"Mes:\s*([A-Za-zÁÉÍÓÚáéíóúñÑ]+)", c0, re.I)
        if m_period and not current_m_key:
            m_l = m_period.group(1).lower()
            if m_l in MONTH_NAME_MAP:
                current_m_key = MONTH_NAME_MAP[m_l]
                bloques.setdefault(current_m_key, {})
                continue

        # Formato B: Fila separadora "mes | agosto"
        if c0.lower() == "mes" and c1:
            m_l = c1.lower()
            current_m_key = MONTH_NAME_MAP.get(m_l, m_l.upper()[:3])
            header_days = None
            day_cols = []
            bloques.setdefault(current_m_key, {})
            continue

        # Fila de números de días (1..31)
        if current_m_key and not day_cols and not header_days:
            r_strs = [str(x).strip() if x is not None else "" for x in r_raw]
            nums_found = [x for x in r_strs if x.isdigit() and 1 <= int(x) <= 31]
            if len(nums_found) >= 5:
                header_days = r_strs
                continue

        # Fila de subtipos ATC / ATD
        if current_m_key and header_days and not day_cols:
            r_strs = [str(x).strip() if x is not None else "" for x in r_raw]
            if any("ATC" in x.upper() or "ATD" in x.upper() for x in r_strs):
                last_d_norm = ""
                for idx in range(2, len(r_raw)):
                    d_val = header_days[idx] if idx < len(header_days) else ""
                    t_val = r_strs[idx] if idx < len(r_strs) else ""
                    if d_val.isdigit():
                        last_d_norm = d_val.zfill(2)
                    elif d_val:
                        last_d_norm = ""
                    t_norm = "atc" if "ATC" in t_val.upper() else ("atd" if "ATD" in t_val.upper() else "")
                    if last_d_norm and t_norm:
                        day_cols.append((idx, last_d_norm, t_norm))
                header_days = None
                continue

        # Filas de personal
        if current_m_key and day_cols and c0 and "total" not in c0.lower() and "numero" not in c0.lower():
            d_dni = c0.replace(".0", "").replace(",", "").strip()
            if d_dni.isdigit() and len(d_dni) >= 6:
                dias_dict = {str(d).zfill(2): {"atc": 0, "atd": 0, "citas": 0, "triajes": 0} for d in range(1, 32)}
                for c_idx, d_str, t_str in day_cols:
                    if c_idx < len(r_raw) and d_str in dias_dict:
                        dias_dict[d_str][t_str] = to_int(r_raw[c_idx])
                bloques[current_m_key][d_dni] = {
                    "nombre": c1,
                    "mes": current_m_key,
                    "dias": dias_dict,
                    "total_atc": sum(v["atc"] for v in dias_dict.values()),
                    "total_atd": sum(v["atd"] for v in dias_dict.values()),
                }

    return bloques


def merge_into_bundle(bundle, atd_records, app_records, diario_blocks):
    """Fusiona registros parciales en el bundle existente sin borrar otras IPRESS."""
    usuarios = bundle.setdefault("usuarios", {})
    atd_atc = bundle.setdefault("atd_atc", {})
    app_map = bundle.setdefault("app", {})
    diario = bundle.setdefault("diario", {})

    stats = {"usuarios_nuevos": 0, "atd_actualizados": 0, "app_actualizados": 0, "diario_actualizados": 0, "estabs": set()}

    # 1. Fusionar ATD/ATC y usuarios
    for rec in atd_records:
        est = rec["estab"]
        stats["estabs"].add(est)
        u_key = find_dni_key(rec["dni"], usuarios)
        a_key = find_dni_key(rec["dni"], atd_atc)
        key = u_key if u_key in usuarios else a_key

        if key not in usuarios:
            usuarios[key] = {
                "dni": key,
                "nombre": rec["nombre"],
                "establecimiento": est,
                "establecimientos": [est],
                "microred": "",
                "colegio": "",
            }
            stats["usuarios_nuevos"] += 1
        else:
            estabs_list = usuarios[key].setdefault("establecimientos", [])
            if est not in estabs_list:
                estabs_list.append(est)

        if key not in atd_atc:
            atd_atc[key] = {
                "dni": key,
                "personal": rec["nombre"],
                "establecimiento_principal": est,
                "establecimientos": [est],
                "consolidado": {"meses": {m: {"atc": 0, "atd": 0} for m in MESES_ORDEN}, "total_atc": 0, "total_atd": 0},
                "por_establecimiento": {},
            }

        entry = atd_atc[key]
        por_est = entry.setdefault("por_establecimiento", {})
        por_est[est] = {
            "meses": rec["meses"],
            "total_atc": rec["total_atc"],
            "total_atd": rec["total_atd"],
        }
        entry["establecimientos"] = list(por_est.keys())

        # Recalcular consolidado y establecimiento principal
        cons_meses = {m: {"atc": 0, "atd": 0} for m in MESES_ORDEN}
        best_est = est
        best_atc = -1
        for e_name, e_data in por_est.items():
            e_tot = to_int(e_data.get("total_atc", 0))
            if e_tot > best_atc:
                best_atc = e_tot
                best_est = e_name
            for m in MESES_ORDEN:
                m_obj = e_data.get("meses", {}).get(m, {})
                cons_meses[m]["atc"] += to_int(m_obj.get("atc", 0))
                cons_meses[m]["atd"] += to_int(m_obj.get("atd", 0))

        entry["establecimiento_principal"] = best_est
        entry["consolidado"] = {
            "meses": cons_meses,
            "total_atc": sum(v["atc"] for v in cons_meses.values()),
            "total_atd": sum(v["atd"] for v in cons_meses.values()),
        }
        stats["atd_actualizados"] += 1

    # 2. Fusionar APP
    for rec in app_records:
        est = rec["estab"]
        stats["estabs"].add(est)
        key = find_dni_key(rec["dni"], usuarios)

        if key in usuarios:
            if not usuarios[key].get("microred") and rec["microred"]:
                usuarios[key]["microred"] = rec["microred"]
            estabs_list = usuarios[key].setdefault("establecimientos", [])
            if est not in estabs_list:
                estabs_list.append(est)

        if key not in app_map:
            app_map[key] = {
                "dni": key,
                "personal": rec["nombre"],
                "consolidado": {"meses": {m: 0 for m in MESES_ORDEN}, "total": 0},
                "por_establecimiento": {},
            }

        entry = app_map[key]
        por_est = entry.setdefault("por_establecimiento", {})
        por_est[est] = {
            "microred": rec["microred"],
            "meses": rec["meses"],
            "total": rec["total"],
        }

        cons_meses = {m: 0 for m in MESES_ORDEN}
        for e_data in por_est.values():
            for m in MESES_ORDEN:
                cons_meses[m] += to_int(e_data.get("meses", {}).get(m, 0))

        entry["consolidado"] = {
            "meses": cons_meses,
            "total": sum(cons_meses.values()),
        }
        stats["app_actualizados"] += 1

    # 3. Fusionar Diario (preservando citas/triajes SIHCE existentes)
    for m_key, staff_dict in diario_blocks.items():
        for raw_dni, new_m in staff_dict.items():
            key = find_dni_key(raw_dni, diario)
            if key not in diario:
                key = find_dni_key(raw_dni, usuarios)
            user_months = diario.setdefault(key, {})
            old_m = user_months.get(m_key, {})
            old_dias = old_m.get("dias", {})

            merged_dias = {}
            for d_num in range(1, 32):
                d_str = str(d_num).zfill(2)
                n_day = new_m["dias"].get(d_str, {})
                o_day = old_dias.get(d_str, {})
                citas = to_int(o_day.get("citas", 0))
                triajes = to_int(o_day.get("triajes", 0))
                his_atc = to_int(n_day.get("atc", 0))
                his_atd = to_int(n_day.get("atd", 0))
                merged_dias[d_str] = {
                    "atc": his_atc + citas + triajes,
                    "atd": his_atd,
                    "citas": citas,
                    "triajes": triajes,
                }

            tot_citas = sum(v["citas"] for v in merged_dias.values())
            tot_triajes = sum(v["triajes"] for v in merged_dias.values())
            entry_m = {
                "mes": m_key,
                "dias": merged_dias,
                "total_atc": sum(v["atc"] for v in merged_dias.values()),
                "total_atd": sum(v["atd"] for v in merged_dias.values()),
            }
            if tot_citas > 0:
                entry_m["total_citas"] = tot_citas
            if tot_triajes > 0:
                entry_m["total_triajes"] = tot_triajes

            user_months[m_key] = entry_m
            stats["diario_actualizados"] += 1

    return stats


def save_all(bundle, data_dir):
    """Guarda DATA_DIARIO.csv, DATA_ATD_ATC.csv, DATA_APP.csv, demo_data.json y demo_data.js."""
    bundle["updated_diario_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    usuarios = bundle.get("usuarios", {})

    # 1. DATA_ATD_ATC.csv (ENE..NOV)
    meses_11 = MESES_ORDEN[:11]
    atd_csv_path = os.path.join(data_dir, "DATA_ATD_ATC.csv")
    atd_header = ["establecimiento", "dni", "personal"]
    for m_k in meses_11:
        atd_header.extend([f"{m_k.lower()}_atc", f"{m_k.lower()}_atd"])
    atd_header.extend(["total_atc", "total_atd"])

    atd_rows = []
    for dni, item in bundle.get("atd_atc", {}).items():
        nom = item.get("personal") or usuarios.get(dni, {}).get("nombre", "")
        por_est = item.get("por_establecimiento") or {}
        if por_est:
            for est_name, est_data in por_est.items():
                m_map = est_data.get("meses", {})
                row = [est_name, dni, nom]
                for m_k in meses_11:
                    m_obj = m_map.get(m_k, {})
                    row.extend([to_int(m_obj.get("atc", 0)), to_int(m_obj.get("atd", 0))])
                row.extend([to_int(est_data.get("total_atc", 0)), to_int(est_data.get("total_atd", 0))])
                atd_rows.append(row)
        else:
            est_name = item.get("establecimiento_principal") or usuarios.get(dni, {}).get("establecimiento", "")
            cons = item.get("consolidado", {})
            m_map = cons.get("meses", {})
            row = [est_name, dni, nom]
            for m_k in meses_11:
                m_obj = m_map.get(m_k, {})
                row.extend([to_int(m_obj.get("atc", 0)), to_int(m_obj.get("atd", 0))])
            row.extend([to_int(cons.get("total_atc", 0)), to_int(cons.get("total_atd", 0))])
            atd_rows.append(row)

    atd_rows.sort(key=lambda r: (str(r[0]), str(r[1])))
    with open(atd_csv_path, "w", newline="", encoding="utf-8") as f_atd:
        w = csv.writer(f_atd)
        w.writerow(atd_header)
        w.writerows(atd_rows)

    # 2. DATA_APP.csv (ENERO..NOVIEMBRE)
    app_csv_path = os.path.join(data_dir, "DATA_APP.csv")
    app_header = [
        "microred", "establecimiento", "dni", "personal",
        "enero", "febrero", "marzo", "abril", "mayo", "junio",
        "julio", "agosto", "setiembre", "octubre", "noviembre", "total"
    ]
    app_rows = []
    for dni, item in bundle.get("app", {}).items():
        nom = item.get("personal") or usuarios.get(dni, {}).get("nombre", "")
        default_mr = usuarios.get(dni, {}).get("microred", "")
        por_est = item.get("por_establecimiento") or {}
        if por_est:
            for est_name, est_data in por_est.items():
                mr = est_data.get("microred") or default_mr
                m_map = est_data.get("meses", {})
                row = [mr, est_name, dni, nom]
                for m_k in meses_11:
                    row.append(to_int(m_map.get(m_k, 0)))
                row.append(to_int(est_data.get("total", 0)))
                app_rows.append(row)
        else:
            est_name = usuarios.get(dni, {}).get("establecimiento", "")
            cons = item.get("consolidado", {})
            m_map = cons.get("meses", {})
            row = [default_mr, est_name, dni, nom]
            for m_k in meses_11:
                row.append(to_int(m_map.get(m_k, 0)))
            row.append(to_int(cons.get("total", 0)))
            app_rows.append(row)

    app_rows.sort(key=lambda r: (str(r[0]), str(r[1]), str(r[2])))
    with open(app_csv_path, "w", newline="", encoding="utf-8") as f_app:
        w = csv.writer(f_app)
        w.writerow(app_header)
        w.writerows(app_rows)

    # 3. DATA_DIARIO.csv
    diario_csv_path = os.path.join(data_dir, "DATA_DIARIO.csv")
    header = ["mes", "dni", "personal"]
    for d in range(1, 32):
        dt = str(d).zfill(2)
        header.extend([f"d{dt}_atc", f"d{dt}_atd"])
    header.extend(["total_atc", "total_atd"])

    diario_rows = []
    for dni, m_dict in bundle.get("diario", {}).items():
        nom = usuarios.get(dni, {}).get("nombre", f"PERSONAL {dni}")
        for m_k, m_val in m_dict.items():
            row = [m_k, dni, nom]
            for d in range(1, 32):
                dt = str(d).zfill(2)
                d_obj = m_val.get("dias", {}).get(dt, {})
                row.append(to_int(d_obj.get("atc", 0)))
                row.append(to_int(d_obj.get("atd", 0)))
            row.append(to_int(m_val.get("total_atc", 0)))
            row.append(to_int(m_val.get("total_atd", 0)))
            diario_rows.append(row)

    diario_rows.sort(key=lambda r: (MESES_ORDEN.index(r[0]) if r[0] in MESES_ORDEN else 99, r[1]))
    with open(diario_csv_path, "w", newline="", encoding="utf-8") as f_csv:
        w = csv.writer(f_csv)
        w.writerow(header)
        w.writerows(diario_rows)

    # 4. demo_data.json y demo_data.js
    demo_json_path = os.path.join(data_dir, "demo_data.json")
    demo_js_path = os.path.join(data_dir, "demo_data.js")
    with open(demo_json_path, "w", encoding="utf-8") as f_json:
        json.dump(bundle, f_json, ensure_ascii=False, indent=2)
    with open(demo_js_path, "w", encoding="utf-8") as f_js:
        f_js.write("window.DEMO_DATA = " + json.dumps(bundle, ensure_ascii=False) + ";\n")

    return diario_rows


MONTH_NUM_MAP = {
    "01": "ENE", "02": "FEB", "03": "MAR", "04": "ABR",
    "05": "MAY", "06": "JUN", "07": "JUL", "08": "AGO",
    "09": "SET", "10": "OCT", "11": "NOV", "12": "DIC",
}


def parse_sihce_citas(wb, file_name):
    """Detecta y extrae SIHCE Citas Reservadas (Admisión)."""
    is_citas = "citas" in file_name.lower()
    ws_citas = None
    for s_name in wb.sheetnames:
        ws = wb[s_name]
        sample = []
        for idx, r in enumerate(ws.iter_rows(values_only=True)):
            if idx >= 5:
                break
            sample.append(" ".join(str(c or "") for c in r).upper())
        row_text = " ".join(sample)
        if "PERSONAL QUE CITA" in row_text or ("citas" in file_name.lower() and "FECHA DE CITA" in row_text):
            is_citas = True
            ws_citas = ws
            break

    if not (is_citas and ws_citas):
        return None

    rows = list(ws_citas.iter_rows(values_only=True))
    if len(rows) < 2:
        return None

    col_staff, col_fecha_cita, col_fecha_crea, col_estab = 35, 10, 16, 1
    header = [str(c or "").strip().upper() for c in rows[0]]
    for idx, h in enumerate(header):
        if "PERSONAL QUE CITA" in h:
            col_staff = idx
        if "FECHA DE CITA" in h:
            col_fecha_cita = idx
        if "FECHA DE CREACI" in h:
            col_fecha_crea = idx
        if "NOMBRE EESS" in h:
            col_estab = idx

    staff_stats = {}
    total_citas = 0
    for r in rows[1:]:
        if not r or col_staff >= len(r) or not r[col_staff]:
            continue
        raw_dni = str(r[col_staff]).strip().replace(".0", "")
        if not raw_dni or not raw_dni.isdigit():
            continue

        f_str = str(r[col_fecha_cita] if col_fecha_cita < len(r) else "" or "").strip()
        if len(f_str) < 10:
            f_str = str(r[col_fecha_crea] if col_fecha_crea < len(r) else "" or "").strip()
        if len(f_str) < 10:
            continue

        m_num, d_num = "", ""
        if len(f_str) >= 10 and f_str[4] == "-" and f_str[7] == "-":
            m_num, d_num = f_str[5:7], f_str[8:10]
        elif "/" in f_str:
            parts = f_str[:10].split("/")
            if len(parts) >= 2:
                d_num, m_num = parts[0].zfill(2), parts[1].zfill(2)
        m_key = MONTH_NUM_MAP.get(m_num)
        if not m_key:
            continue

        estab = str(r[col_estab] if col_estab < len(r) else "" or "SAN SEBASTIAN").strip() or "SAN SEBASTIAN"
        info = staff_stats.setdefault(raw_dni, {"estab": estab, "months": {}})
        m_dict = info["months"].setdefault(m_key, {})
        m_dict[d_num] = m_dict.get(d_num, 0) + 1
        total_citas += 1

    return {"type": "CITAS", "label": "SIHCE Citas de Admisión", "data": staff_stats, "total": total_citas}


def parse_sihce_triajes(wb, file_name):
    """Detecta y extrae SIHCE Triaje de Enfermería."""
    is_triaje = "triaje" in file_name.lower()
    ws_triaje = None
    for s_name in wb.sheetnames:
        ws = wb[s_name]
        if re.search(r"triaje", s_name, re.I):
            is_triaje = True
            ws_triaje = ws
            break
        sample = []
        for idx, r in enumerate(ws.iter_rows(values_only=True)):
            if idx >= 15:
                break
            sample.append(" ".join(str(c or "") for c in r).upper())
        row_text = " ".join(sample)
        if "PERSONAL QUE REGISTR" in row_text or "PACIENTES TRIADOS" in row_text:
            is_triaje = True
            ws_triaje = ws
            break

    if not (is_triaje and ws_triaje):
        return None

    rows = list(ws_triaje.iter_rows(values_only=True))
    if len(rows) < 14:
        return None

    col_staff, col_fecha, estab_header = 22, 21, "SAN SEBASTIAN"
    for r in rows[:12]:
        row_str = " ".join(str(c or "") for c in r).upper()
        if "ESTABLECIMIENTO" in row_str and len(r) > 1 and r[1]:
            estab_header = str(r[1]).strip()
        if "PERSONAL QUE REGISTR" in row_str:
            for idx, c in enumerate(r):
                cu = str(c or "").upper()
                if "PERSONAL QUE REGISTR" in cu:
                    col_staff = idx
                if "FECHA DE ATENCION" in cu:
                    col_fecha = idx

    staff_stats = {}
    total_triajes = 0
    for r in rows[13:]:
        if not r or col_staff >= len(r) or not r[col_staff]:
            continue
        raw_dni = re.sub(r"\D", "", str(r[col_staff]).strip())
        if len(raw_dni) < 6:
            continue
        f_str = str(r[col_fecha] if col_fecha < len(r) else "" or "").strip()
        if len(f_str) < 10:
            continue

        m_num, d_num = "", ""
        if "/" in f_str:
            parts = f_str[:10].split("/")
            if len(parts) >= 2:
                d_num, m_num = parts[0].zfill(2), parts[1].zfill(2)
        elif len(f_str) >= 10 and f_str[4] == "-" and f_str[7] == "-":
            m_num, d_num = f_str[5:7], f_str[8:10]
        m_key = MONTH_NUM_MAP.get(m_num)
        if not m_key:
            continue

        info = staff_stats.setdefault(raw_dni, {"estab": estab_header, "months": {}})
        m_dict = info["months"].setdefault(m_key, {})
        m_dict[d_num] = m_dict.get(d_num, 0) + 1
        total_triajes += 1

    return {"type": "TRIAJES", "label": "SIHCE Triajes de Enfermería", "data": staff_stats, "total": total_triajes}


def merge_sihce_into_bundle(bundle, sihce_res):
    """Fusiona citas o triajes SIHCE en diario, usuarios y atd_atc."""
    usuarios = bundle.setdefault("usuarios", {})
    atd_atc = bundle.setdefault("atd_atc", {})
    diario = bundle.setdefault("diario", {})

    s_type = sihce_res["type"]
    s_data = sihce_res["data"]
    months_set = set()
    updated_staff = 0

    for raw_dni, staff_obj in s_data.items():
        est = staff_obj["estab"]
        key = find_dni_key(raw_dni, usuarios)
        if key not in usuarios:
            usuarios[key] = {
                "dni": key,
                "nombre": f"PERSONAL {key}",
                "establecimiento": est,
                "establecimientos": [est],
                "microred": "CUSCO",
                "colegio": "ADMISIÓN SIHCE" if s_type == "CITAS" else "ENFERMERÍA / TRIAJE",
            }

        if key not in atd_atc:
            atd_atc[key] = {
                "dni": key,
                "personal": usuarios[key]["nombre"],
                "establecimiento_principal": est,
                "establecimientos": [est],
                "consolidado": {"meses": {m: {"atc": 0, "atd": 0} for m in MESES_ORDEN}, "total_atc": 0, "total_atd": 0},
                "por_establecimiento": {est: {"meses": {m: {"atc": 0, "atd": 0} for m in MESES_ORDEN}, "total_atc": 0, "total_atd": 0}},
            }

        user_months = diario.setdefault(key, {})
        for m_key, days_obj in staff_obj["months"].items():
            months_set.add(m_key)
            m_entry = user_months.setdefault(m_key, {
                "mes": m_key,
                "dias": {str(d).zfill(2): {"atc": 0, "atd": 0, "citas": 0, "triajes": 0} for d in range(1, 32)},
                "total_atc": 0,
                "total_atd": 0,
            })
            dias = m_entry.setdefault("dias", {})
            added_sum = 0
            for d_num in range(1, 32):
                d_str = str(d_num).zfill(2)
                o_day = dias.get(d_str, {})
                prev_citas = to_int(o_day.get("citas", 0))
                prev_triajes = to_int(o_day.get("triajes", 0))
                his_atc = max(0, to_int(o_day.get("atc", 0)) - prev_citas - prev_triajes)
                new_citas = to_int(days_obj.get(d_str, 0)) if s_type == "CITAS" else prev_citas
                new_triajes = to_int(days_obj.get(d_str, 0)) if s_type == "TRIAJES" else prev_triajes
                dias[d_str] = {
                    "atc": his_atc + new_citas + new_triajes,
                    "atd": to_int(o_day.get("atd", 0)),
                    "citas": new_citas,
                    "triajes": new_triajes,
                }
                added_sum += his_atc + new_citas + new_triajes

            m_entry["total_atc"] = added_sum
            m_entry["total_citas"] = sum(v["citas"] for v in dias.values())
            m_entry["total_triajes"] = sum(v["triajes"] for v in dias.values())

            if m_key in atd_atc[key].get("consolidado", {}).get("meses", {}):
                atd_atc[key]["consolidado"]["meses"][m_key]["atc"] = added_sum
            p_est = atd_atc[key].get("establecimiento_principal") or est
            if p_est in atd_atc[key].get("por_establecimiento", {}) and m_key in atd_atc[key]["por_establecimiento"][p_est].get("meses", {}):
                atd_atc[key]["por_establecimiento"][p_est]["meses"][m_key]["atc"] = added_sum

        atd_atc[key]["consolidado"]["total_atc"] = sum(
            to_int(v.get("atc", 0)) for v in atd_atc[key]["consolidado"]["meses"].values()
        )
        p_est = atd_atc[key].get("establecimiento_principal") or est
        if p_est in atd_atc[key].get("por_establecimiento", {}):
            atd_atc[key]["por_establecimiento"][p_est]["total_atc"] = sum(
                to_int(v.get("atc", 0)) for v in atd_atc[key]["por_establecimiento"][p_est]["meses"].values()
            )
        updated_staff += 1

    return {"staff": updated_staff, "months": sorted(months_set), "total": sihce_res["total"], "label": sihce_res["label"]}


def seleccionar_archivo_dialog():
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        path = filedialog.askopenfilename(
            title="Selecciona Excel (Reporte 40, Citas SIHCE o Triajes SIHCE)",
            filetypes=[("Archivos Excel", "*.xlsx *.xls"), ("Todos los archivos", "*.*")],
        )
        root.destroy()
        return path
    except Exception:
        return None


def main():
    parser = argparse.ArgumentParser(description="Fusión parcial de Reporte 40 por IPRESS")
    parser.add_argument("--file", "-f", help="Ruta al archivo Excel parcial", default=None)
    parser.add_argument("--no-upload", action="store_true", help="No preguntar por subida a Google Sheets")
    args = parser.parse_args()

    excel_path = args.file
    if not excel_path:
        excel_path = seleccionar_archivo_dialog()
    if not excel_path:
        default_cand = os.path.join(BASE_DIR, "REPORTE_40_20260101_20261130.xlsx")
        if os.path.exists(default_cand):
            excel_path = default_cand
        else:
            print("[X] No se seleccionó archivo.")
            return

    excel_path = os.path.abspath(excel_path)
    if not os.path.exists(excel_path):
        print(f"[X] No existe el archivo: {excel_path}")
        return

    data_dir = os.path.join(BASE_DIR, "data")
    demo_json_path = os.path.join(data_dir, "demo_data.json")

    print("=" * 70)
    print("   FUSIÓN PARCIAL POR IPRESS (SIN BORRAR AVANCES PREVIOS)")
    print("=" * 70)
    print(f"[+] Archivo Excel: {os.path.basename(excel_path)}")

    # 1. Respaldo obligatorio antes de tocar nada
    backup_dir, copied = crear_respaldo(data_dir)
    print(f"[✓] Copia de respaldo creada en:\n    {backup_dir}")
    print(f"    Archivos respaldados: {', '.join(copied)}")

    # 2. Cargar bundle actual
    with open(demo_json_path, "r", encoding="utf-8") as f:
        bundle = json.load(f)

    prev_users = len(bundle.get("usuarios", {}))
    prev_atd = len(bundle.get("atd_atc", {}))

    # 3. Detectar tipo de Excel (SIHCE Citas / Triajes o Reporte 40 parcial)
    wb = openpyxl.load_workbook(excel_path, read_only=True, data_only=True)
    sihce_res = parse_sihce_citas(wb, os.path.basename(excel_path)) or parse_sihce_triajes(wb, os.path.basename(excel_path))

    if sihce_res:
        s_stats = merge_sihce_into_bundle(bundle, sihce_res)
        wb.close()
        diario_rows = save_all(bundle, data_dir)
        print("\n" + "-" * 60)
        print(f"  RESUMEN DE FUSIÓN {s_stats['label'].upper()}")
        print("-" * 60)
        print(f"  • Registros procesados:         {s_stats['total']}")
        print(f"  • Trabajadores actualizados:    {s_stats['staff']}")
        print(f"  • Meses afectados:              {', '.join(s_stats['months'])}")
        print("-" * 60)
        print("[✓] Archivos actualizados: data/demo_data.json, data/demo_data.js, data/DATA_DIARIO.csv, data/DATA_ATD_ATC.csv, data/DATA_APP.csv")
        if not args.no_upload and subir_a_google_sheets:
            for m_k in s_stats["months"]:
                m_nom = MONTH_KEY_TO_NAME.get(m_k, m_k).upper()
                resp = input(f"\n  >>> ¿Deseas subir el diario de {m_nom} ({m_k}) a Google Sheets ahora? (si/no): ").strip().lower()
                if resp in ("si", "s", "sí", "yes", "y"):
                    filas_mes = [r for r in diario_rows if r[0] == m_k]
                    subir_a_google_sheets(filas_mes, m_k)
        return

    atd_records = parse_atd_atc_sheet(wb)
    app_records = parse_app_sheet(wb)
    diario_blocks = parse_diario_sheet(wb)
    wb.close()

    # 4. Fusionar
    stats = merge_into_bundle(bundle, atd_records, app_records, diario_blocks)
    diario_rows = save_all(bundle, data_dir)

    print("\n" + "-" * 60)
    print("  RESUMEN DE FUSIÓN PARCIAL COMPLETADA")
    print("-" * 60)
    print(f"  • IPRESS fusionadas:            {', '.join(sorted(stats['estabs']))}")
    print(f"  • Usuarios totales:             {prev_users} -> {len(bundle['usuarios'])} (+{stats['usuarios_nuevos']} nuevos)")
    print(f"  • Registros ATD/ATC fusionados: {stats['atd_actualizados']} (total DNIs: {prev_atd} -> {len(bundle['atd_atc'])})")
    print(f"  • Registros APP fusionados:     {stats['app_actualizados']}")
    print(f"  • Meses diarios detectados:     {', '.join(diario_blocks.keys()) or 'Ninguno'} ({stats['diario_actualizados']} registros)")
    print("-" * 60)
    print("[✓] Archivos actualizados: data/demo_data.json, data/demo_data.js, data/DATA_DIARIO.csv, data/DATA_ATD_ATC.csv, data/DATA_APP.csv")

    if not args.no_upload and diario_blocks and subir_a_google_sheets:
        for m_k in diario_blocks.keys():
            m_nom = MONTH_KEY_TO_NAME.get(m_k, m_k).upper()
            resp = input(f"\n  >>> ¿Deseas subir el diario de {m_nom} ({m_k}) a Google Sheets ahora? (si/no): ").strip().lower()
            if resp in ("si", "s", "sí", "yes", "y"):
                filas_mes = [r for r in diario_rows if r[0] == m_k]
                subir_a_google_sheets(filas_mes, m_k)


if __name__ == "__main__":
    main()

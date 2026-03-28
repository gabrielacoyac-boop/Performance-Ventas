import streamlit as st
import pandas as pd
import os
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta
from db import run_query

# ─── PAGE CONFIG ────────────────────────────────────────────────────────────
st.set_page_config(page_title="Ventas MX", layout="wide", page_icon="🚗")

# ─── HELPERS ────────────────────────────────────────────────────────────────
KC_PROVIDERS = ("'KUNA OD','KAVAK FINANCIAMIENTO','Kavak Capital'")

# ─── HUB_2 MAPPING (Tableau calculated field "Hub_2") ───────────────────────
HUB_2_MAPPING = {
    'Kavak Antara':                ['CDMX - ANTARA FASHION HALL', 'ANEXO ANTARA DETAIL', 'KAVAK ANTARA FASHION HALL'],
    'Kavak Agencia - Financiamiento': ['AGENCIA - FINANCIAMIENTO'],
    'Kavak Artz Pedregal':         ['CDMX - ARTZ PEDREGAL', 'KAVAK ARTZ PEDREGAL', 'KAVAK - PEDREGAL'],
    'Kavak Antea':                 ['QRO - ANTEA', 'KAVAK ANTEA'],
    'Kavak Casa Cliente':          ['CASA CLIENTE'],
    'Kavak Constituyentes':        ['KAVAK - CONSTITUYENTE', 'CDMX - CONSTITUYENTES'],
    'Kavak Cosmopol':              ['EDOMEX - COSMOPOL', 'KAVAK COSMOPOL', 'KAVAK - EDOMEX - COSMOPOL'],
    'Kavak El Rosario':            ['CDMX - EL ROSARIO TOWN CENTER', 'KAVAK EL ROSARIO TOWN CENTER', 'KAVAK - CDMX - EL ROSARIO TOWN CENTER'],
    'Kavak Explanada':             ['PUE - EXPLANADA HQ', 'PUE - EXPLANADA', 'HQ EXPLANADA', 'KAVAK - PUE - EXPLANADA', 'KAVAK EXPLANADA'],
    'Kavak Fashion Drive':         ['MTY - HQ FASHION DRIVE', 'MTY - FASHION DRIVE', 'HQ FASHION DRIVE', 'KAVAK - MTY - FASHION DRIVE', 'KAVAK FASHION DRIVE'],
    'Kavak Florencia':             ['CDMX - FLORENCIA', 'KAVAK FLORENCIA', 'KAVAK - FLORENCIA'],
    'Kavak Fortuna':               ['CDMX - PLAZA FORTUNA', 'KAVAK PLAZA FORTUNA', 'KAVAK - FORTUNA', 'KAVAK PLAZA FORTUNA - SHOWROOM'],
    'Kavak Forum Cuernavaca':      ['CUE - FÓRUM CUERNAVACA', 'KAVAK FORUM CUERNAVACA'],
    'Kavak HQ Guadalajara':        ['GDL - HQ GUADALAJARA', 'KAVAK - HQ - GUADALAJARA'],
    'Kavak HQ Tlaquepaque':        ['GDL - HQ TLAQUEPAQUE', 'KAVAK TLAQUEPAQUE'],
    'Kavak Interlomas':            ['EDOMEX - INTERLOMAS', 'KAVAK INTERLOMAS', 'KAVAK - ESTADO DE MEXICO - INTERLOMAS'],
    'Kavak Las Antenas':           ['CDMX - LAS ANTENAS', 'KAVAK LAS ANTENAS'],
    'Kavak Las Torres':            ['KAVAK - PUE - LAS TORRES', 'PUE - LAS TORRES', 'KAVAK LAS TORRES'],
    'Kavak Lerma':                 ['WH - LERMA 2', 'EDOMEX - WH LERMA', 'EDOMEX - WH LERMA 6', 'EDOMEX - HQ LERMA', 'KAVAK LERMA', 'KAVAK - LERMA', 'KAVAK WH LERMA'],
    'Kavak Midtown':               ['GDL - MIDTOWN', 'KAVAK MIDTOWN GUADALAJARA', 'KAVAK - GDL - MIDTOWN'],
    'Kavak Mixcoac':               ['KAVAK - MIXCOAC', 'CDMX - MIXCOAC'],
    'Kavak Nuevo Sur':             ['MTY - NUEVO SUR', 'KAVAK NUEVO SUR'],
    'Kavak Outlet Lerma':          ['EDOMEX - PLAZA OUTLET LERMA'],
    'Kavak Parque Puebla':         ['PUE - PARQUE PUEBLA'],
    'Kavak Paseo Queretaro':       ['QRO - PASEO QUERÉTARO', 'KAVAK PASEO QUERÉTARO'],
    'Kavak Patio Santa Fe':        ['CDMX - PATIO SANTA FE', 'KAVAK PATIO SANTA FE', 'KAVAK - SANTA FE'],
    'Kavak Patio Toluca':          ['EDOMEX - PATIO TOLUCA', 'KAVAK PATIO TOLUCA'],
    'Kavak Portal Centro':         ['CDMX - PORTAL CENTRO', 'KAVAK PORTAL CENTRO'],
    'Kavak Punto Sur':             ['GDL - PUNTO SUR', 'KAVAK - GDL - PUNTO SUR', 'KAVAK PUNTO SUR'],
    'Kavak Punto Valle':           ['MTY - PUNTO VALLE', 'KAVAK MTY - PUNTO VALLE', 'KAVAK PUNTO VALLE'],
    'Kavak Puerta la Victoria':    ['QRO - PUERTA LA VICTORIA', 'KAVAK PUERTA LA VICTORIA', 'KAVAK - QRO - PUERTA LA VICTORIA'],
    'Kavak QRO Kavak City':        ['QRO - KAVAK CITY', 'KAVAK CITY QRO'],
    'Kavak San Angel':             ['CDMX - SAN ÁNGEL', 'KAVAK PORTAL SAN ÁNGEL', 'KAVAK - SAN ANGEL'],
    'Kavak Tlalnepantla':          ['EDOMEX - TLALNEPANTLA', 'KAVAK TLALNEPANTLA', 'KAVAK - ESTADO DE MEXICO - TLALNEPANTLA'],
    'Kavak Tlalpan':               ['CDMX - PATIO TLALPAN', 'KAVAK PATIO TLALPAN', 'KAVAK - PATIO TLALPAN'],
    'Kavak Virtual':               ['KAVAK VIRTUAL'],
    'Kavak Xola':                  ['CDMX - XOLA', 'KAVAK - XOLA'],
}

def date_trunc_expr(groupby: str, col: str = "fecha_evento") -> str:
    if groupby == "day":
        return f"{col}::date"
    elif groupby == "week":
        return f"date_trunc('week', {col})::date"
    return f"date_trunc('month', {col})::date"

def fmt_date_col(groupby: str, d) -> str:
    if pd.isna(d):
        return ""
    if hasattr(d, "date"):          # pandas Timestamp
        d = d.date()
    elif isinstance(d, str):
        try:
            d = pd.to_datetime(d).date()
        except Exception:
            return str(d)
    if groupby == "day":
        return d.strftime("%-d-%b")
    elif groupby == "week":
        return f"Sem {d.strftime('%d-%b')}"
    return d.strftime("%b-%Y")

def region_case(col: str) -> str:
    return f"""CASE
        WHEN {col} ILIKE 'CDMX%' OR {col} ILIKE 'EDOMEX%' THEN 'CDMX/EDOMEX'
        WHEN {col} ILIKE 'GDL%' THEN 'Guadalajara'
        WHEN {col} ILIKE 'MTY%' OR {col} ILIKE 'MONTERREY%' THEN 'Monterrey'
        WHEN {col} ILIKE 'PUE%' THEN 'Puebla'
        WHEN {col} ILIKE 'CUE%' THEN 'Cuernavaca'
        WHEN {col} ILIKE 'QRO%' OR {col} ILIKE 'QUER%' THEN 'Queretaro'
        ELSE 'Otro'
    END"""

def pct(num, den):
    if den == 0 or pd.isna(den) or pd.isna(num):
        return None
    return round(100.0 * num / den, 1)

def hub2_case_expr() -> str:
    cases = []
    for name, raw_list in HUB_2_MAPPING.items():
        esc = name.replace("'", "''")
        raws = ", ".join(f"'{r.upper()}'" for r in raw_list)
        cases.append(f"WHEN UPPER(TRIM(reservation_hub_name)) IN ({raws}) THEN '{esc}'")
    return "CASE " + " ".join(cases) + " ELSE 'Otro' END"

BANCO_GROUP_CASE = (
    f"CASE"
    f" WHEN metodo_de_pago = 'Financing' AND financing_provider IN ({KC_PROVIDERS}) THEN 'Kuna'"
    f" WHEN metodo_de_pago = 'Financing' AND financing_provider IS NULL THEN 'Null'"
    f" WHEN metodo_de_pago = 'Financing' THEN 'Partner'"
    f" ELSE 'Contado'"
    f" END"
)

PERFIL_GROUP_CASE = (
    "CASE"
    " WHEN perfil IS NULL OR UPPER(TRIM(perfil)) = 'ZR' THEN 'Z_R&Null'"
    " ELSE perfil"
    " END"
)

# key → (label para UI, expresión SQL para query)
VAR1_OPTIONS = {
    "metodo_de_pago":        ("Método de Pago",         "metodo_de_pago"),
    "banco_group":           ("Banco (grupo)",           BANCO_GROUP_CASE),
    "region":                ("Región",                  region_case("reservation_hub_name")),
    "asig_reserva_hub":      ("Asig. Reserva Hub",      "res_hub_homologado"),
    "asig_reserva_region":   ("Asig. Reserva Región",   "res_region"),
    "hub_stock":             ("Hub Stock",               "stock_hub_velocity"),
    "region_stock":          ("Región Stock",            "stock_region_velocity"),
    "perfil_group":          ("Perfil (agrupado)",       PERFIL_GROUP_CASE),
    "tipo_de_auto":          ("Tipo de Auto",            "tipo_de_auto"),
    "trade_in":              ("Trade-In",                "CAST(trade_in AS VARCHAR)"),
}

# ─── SIDEBAR ────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("📊 Variables & Filtros")

    agrupar_f = st.selectbox(
        "Agrupar fecha",
        ["day", "week", "month"],
        format_func=lambda x: {"day": "Día", "week": "Semana", "month": "Mes"}[x],
    )
    n_periodos = st.number_input("# Períodos", min_value=1, max_value=90, value=12)

    st.divider()

    mtd_wtd = st.selectbox("MTD / WTD", ["All", "MTD", "WTD"])
    b2b_filter = st.selectbox("B2B", ["No", "Yes", "All"])
    trade_in_filter = st.selectbox("Trade-In", ["All", "Yes", "No"])

    @st.cache_data(ttl=3600)
    def get_filter_options():
        return run_query("""
            SELECT DISTINCT financing_provider, reservation_hub_name, perfil, tipo_de_auto
            FROM serving.bookings_history
            WHERE fecha_reserva::date >= '2024-01-01'
        """)

    with st.spinner("Cargando filtros…"):
        opts = get_filter_options()

    metodo_pago = st.multiselect(
        "Método de Pago",
        ["Cash payment", "Financing"],
    )
    bancos = st.multiselect(
        "Banco",
        sorted(opts["financing_provider"].dropna().unique().tolist()),
    )
    hubs = st.multiselect(
        "Hub de Reserva",
        sorted([x for x in opts["reservation_hub_name"].dropna().unique() if x and x != "null"]),
    )
    regiones = st.multiselect(
        "Región",
        ["CDMX/EDOMEX", "Cuernavaca", "Guadalajara", "Monterrey", "Otro", "Puebla", "Queretaro"],
    )
    hubs_2 = st.multiselect(
        "Hub (agrupado)",
        sorted(HUB_2_MAPPING.keys()),
    )
    perfiles = st.multiselect(
        "Perfil",
        sorted(opts["perfil"].dropna().unique().tolist()),
    )
    tipo_autos = st.multiselect(
        "Tipo de Auto",
        sorted(opts["tipo_de_auto"].dropna().unique().tolist()),
    )

# ─── DATE RANGE ─────────────────────────────────────────────────────────────
today = date.today()
if mtd_wtd == "MTD":
    start_date = today.replace(day=1)
    end_date = today - timedelta(days=1)
elif mtd_wtd == "WTD":
    start_date = today - timedelta(days=today.weekday())
    end_date = today - timedelta(days=1)
elif agrupar_f == "day":
    end_date = today - timedelta(days=1)
    start_date = end_date - timedelta(days=n_periodos - 1)
elif agrupar_f == "week":
    end_date = today - timedelta(days=1)
    start_date = end_date - timedelta(weeks=n_periodos - 1)
else:  # month
    end_date = today - timedelta(days=1)
    start_date = (today.replace(day=1) - relativedelta(months=n_periodos - 1))

# ─── WHERE CLAUSE BUILDER ───────────────────────────────────────────────────
def build_base_conditions() -> list:
    conds = []
    if b2b_filter == "No":
        conds.append("b2b = 0")
    elif b2b_filter == "Yes":
        conds.append("b2b = 1")
    if trade_in_filter == "Yes":
        conds.append("trade_in = true")
    elif trade_in_filter == "No":
        conds.append("(trade_in = false OR trade_in IS NULL)")
    if metodo_pago:
        vals = "','".join(metodo_pago)
        conds.append(f"metodo_de_pago IN ('{vals}')")
    if bancos:
        vals = "','".join(bancos)
        conds.append(f"financing_provider IN ('{vals}')")
    if hubs:
        vals = "','".join(hubs)
        conds.append(f"reservation_hub_name IN ('{vals}')")
    if regiones:
        vals = "','".join(regiones)
        conds.append(f"{region_case('reservation_hub_name')} IN ('{vals}')")
    if hubs_2:
        raw_hubs = []
        for h2 in hubs_2:
            raw_hubs.extend(HUB_2_MAPPING.get(h2, []))
        if raw_hubs:
            vals = "','".join(raw_hubs)
            conds.append(f"UPPER(TRIM(reservation_hub_name)) IN ('{vals}')")
    if perfiles:
        vals = "','".join(perfiles)
        conds.append(f"perfil IN ('{vals}')")
    if tipo_autos:
        vals = "','".join(tipo_autos)
        conds.append(f"tipo_de_auto IN ('{vals}')")
    return conds

def base_conds_sql() -> str:
    conds = build_base_conditions()
    return ("AND " + " AND ".join(conds)) if conds else ""

# ─── APPLY FILTERS (session state) ──────────────────────────────────────────
# groupby / start / end cambian EN VIVO (sin botón)
# conds (filtros pesados) requieren "Aplicar filtros"
if "af_conds" not in st.session_state:
    st.session_state["af_conds"] = base_conds_sql()

with st.sidebar:
    st.divider()
    if st.button("🔄 Aplicar filtros", type="primary", use_container_width=True):
        st.session_state["af_conds"] = base_conds_sql()

af = {
    "start":   str(start_date),
    "end":     str(end_date),
    "groupby": agrupar_f,
    "conds":   st.session_state["af_conds"],
}

# ─── TITLE ───────────────────────────────────────────────────────────────────
st.markdown(
    f"""<div style='background:#2c2c2c;padding:14px 20px;border-radius:8px;margin-bottom:16px'>
    <h2 style='color:white;margin:0;text-align:center'>Ventas MX</h2>
    <p style='color:#aaa;text-align:center;margin:4px 0 0'>
    {af["start"]} → {af["end"]} &nbsp;|&nbsp;
    Agrupado por <b>{{"day":"Día","week":"Semana","month":"Mes"}}[af["groupby"]]</b>
    </p></div>""",
    unsafe_allow_html=True,
)

# ─── TABS ────────────────────────────────────────────────────────────────────
tab_pipe, tab_summary, tab_share, tab_sla, tab_detalle, tab_preguntas, tab_v2b = st.tabs(
    ["📊 Pipe por Etapa", "📋 Summary", "🔀 Share", "⏱️ SLA's", "🔍 Detalle B2C", "💬 Preguntas", "🚶 V2B"]
)

# ════════════════════════════════════════════════════════════════════════════
# TAB: SUMMARY
# ════════════════════════════════════════════════════════════════════════════
with tab_summary:
    @st.cache_data(ttl=300)
    def get_summary(start, end, groupby, conds):
        date_expr = date_trunc_expr(groupby)
        sql = f"""
        WITH bh AS (
            SELECT id, email, fecha_reserva, fecha_origen, fecha_handoff, fecha_aprobacion,
                   fecha_cancelacion_reserva, fecha_venta_declarada, fecha_cancelacion_venta,
                   fecha_entrega, devolucion_date, b2b, trade_in, metodo_de_pago,
                   financing_provider, reservation_hub_name, perfil, tipo_de_auto, estimate_flag
            FROM (
                SELECT id, email, fecha_reserva, fecha_origen, fecha_handoff, fecha_aprobacion,
                       fecha_cancelacion_reserva, fecha_venta_declarada, fecha_cancelacion_venta,
                       fecha_entrega, devolucion_date, b2b, trade_in, metodo_de_pago,
                       financing_provider, reservation_hub_name, perfil, tipo_de_auto,
                       estimate_flag, booking_creation_date,
                       ROW_NUMBER() OVER (PARTITION BY id ORDER BY booking_creation_date) AS rn
                FROM serving.bookings_history
            ) t WHERE rn = 1
        ),
        ca_canc_v AS (
            SELECT DISTINCT t.id
            FROM bh t
            INNER JOIN bh t2
                ON t.email = t2.email
               AND t2.fecha_reserva > t.fecha_reserva
               AND t2.fecha_reserva <= t.fecha_reserva + INTERVAL '30 days'
               AND t2.fecha_venta_declarada IS NOT NULL
            WHERE t.fecha_cancelacion_venta IS NOT NULL
              AND t.fecha_entrega IS NULL
              AND t.fecha_venta_declarada IS NOT NULL
        ),
        ca_dev AS (
            SELECT DISTINCT t.id
            FROM bh t
            INNER JOIN bh t2
                ON t.email = t2.email
               AND t2.fecha_reserva > t.fecha_entrega
               AND t2.fecha_reserva <= t.fecha_entrega + INTERVAL '90 days'
               AND t2.fecha_entrega IS NOT NULL
            WHERE t.devolucion_date IS NOT NULL
              AND t.fecha_entrega IS NOT NULL
        ),
        eventos AS (
            SELECT id, fecha_reserva AS fecha_evento, 'reserva_bruta' AS tipo,
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE fecha_reserva IS NOT NULL
            UNION ALL
            SELECT id, fecha_origen, 'reserva_neta',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE fecha_origen IS NOT NULL
            UNION ALL
            SELECT id, fecha_handoff, 'hand_off',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE fecha_handoff IS NOT NULL
              AND metodo_de_pago = 'Financing'
              AND estimate_flag = 1
            UNION ALL
            SELECT id, fecha_aprobacion, 'aprobacion',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE fecha_aprobacion IS NOT NULL
              AND metodo_de_pago = 'Financing'
              AND estimate_flag = 1
            UNION ALL
            SELECT id, fecha_cancelacion_reserva, 'cancelacion_r',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE fecha_cancelacion_reserva IS NOT NULL AND estimate_flag = 1
            UNION ALL
            SELECT id, fecha_venta_declarada, 'venta_bruta',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE fecha_venta_declarada IS NOT NULL
            UNION ALL
            SELECT id, fecha_cancelacion_venta, 'cancelacion_v',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE fecha_cancelacion_venta IS NOT NULL
              AND fecha_entrega IS NULL
            UNION ALL
            SELECT id, fecha_entrega, 'entrega_bruta',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE fecha_entrega IS NOT NULL
            UNION ALL
            SELECT id, devolucion_date, 'devolucion',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE devolucion_date IS NOT NULL
            -- Sub-métricas para CRs correctos
            UNION ALL
            -- Venta Bruta Financing (para CR App-Venta)
            SELECT id, fecha_venta_declarada, 'venta_bruta_fina',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE fecha_venta_declarada IS NOT NULL
              AND metodo_de_pago = 'Financing'
            UNION ALL
            -- Cancelacion R Financing con Aprobacion pero sin Venta (para CR App-Venta)
            SELECT id, fecha_cancelacion_reserva, 'canc_r_fina_sin_venta',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE fecha_cancelacion_reserva IS NOT NULL
              AND metodo_de_pago = 'Financing'
              AND estimate_flag = 1
              AND fecha_aprobacion IS NOT NULL
              AND fecha_venta_declarada IS NULL
            UNION ALL
            -- Cancelacion R Financing sin Aprobacion (para CR Res-App)
            SELECT id, fecha_cancelacion_reserva, 'canc_r_fina_sin_app',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE fecha_cancelacion_reserva IS NOT NULL
              AND metodo_de_pago = 'Financing'
              AND estimate_flag = 1
              AND fecha_aprobacion IS NULL
            UNION ALL
            -- Cancelacion R Financing con HO pero sin Aprobacion (para CR HO-App)
            SELECT id, fecha_cancelacion_reserva, 'canc_r_fina_sin_app_con_ho',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE fecha_cancelacion_reserva IS NOT NULL
              AND metodo_de_pago = 'Financing'
              AND estimate_flag = 1
              AND fecha_handoff IS NOT NULL
              AND fecha_aprobacion IS NULL
            UNION ALL
            -- Cancelacion R Financing sin HO (para CR Res-HO)
            SELECT id, fecha_cancelacion_reserva, 'canc_r_fina_sin_ho',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE fecha_cancelacion_reserva IS NOT NULL
              AND metodo_de_pago = 'Financing'
              AND estimate_flag = 1
              AND fecha_handoff IS NULL
            UNION ALL
            -- Cancelaciones de Venta por Cambio de Auto (para %Cancelacion V. Neta)
            SELECT t.id, t.fecha_cancelacion_venta, 'cancelacion_v_ca',
                   t.b2b, t.trade_in, t.metodo_de_pago, t.financing_provider,
                   t.reservation_hub_name, t.perfil, t.tipo_de_auto
            FROM bh t
            INNER JOIN ca_canc_v c ON t.id = c.id
            WHERE t.fecha_cancelacion_venta IS NOT NULL
              AND t.fecha_entrega IS NULL
              AND t.fecha_venta_declarada IS NOT NULL
            UNION ALL
            -- Devoluciones por Cambio de Auto (para %Devolucion Neta)
            SELECT t.id, t.devolucion_date, 'devolucion_ca',
                   t.b2b, t.trade_in, t.metodo_de_pago, t.financing_provider,
                   t.reservation_hub_name, t.perfil, t.tipo_de_auto
            FROM bh t
            INNER JOIN ca_dev c ON t.id = c.id
            WHERE t.devolucion_date IS NOT NULL
              AND t.fecha_entrega IS NOT NULL
            UNION ALL
            -- Devoluciones Kuna (para P. Kuna Entrega Neta)
            SELECT id, devolucion_date, 'devolucion_kc',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto
            FROM bh
            WHERE devolucion_date IS NOT NULL
              AND financing_provider IN ({KC_PROVIDERS})
              AND metodo_de_pago = 'Financing'
        ),
        filtered AS (
            SELECT * FROM eventos
            WHERE fecha_evento::date BETWEEN '{start}' AND '{end}'
            {conds}
        ),
        grouped AS (
            SELECT
                {date_expr} AS fecha,
                SUM(CASE WHEN tipo = 'reserva_bruta'              THEN 1 ELSE 0 END) AS reserva_bruta,
                SUM(CASE WHEN tipo = 'reserva_neta'               THEN 1 ELSE 0 END) AS reserva_neta,
                SUM(CASE WHEN tipo = 'hand_off'                   THEN 1 ELSE 0 END) AS hand_off,
                SUM(CASE WHEN tipo = 'aprobacion'                 THEN 1 ELSE 0 END) AS aprobacion,
                SUM(CASE WHEN tipo = 'cancelacion_r'              THEN 1 ELSE 0 END) AS cancelacion_r,
                SUM(CASE WHEN tipo = 'venta_bruta'                THEN 1 ELSE 0 END) AS venta_bruta,
                SUM(CASE WHEN tipo = 'cancelacion_v'              THEN 1 ELSE 0 END) AS cancelacion_v,
                SUM(CASE WHEN tipo = 'entrega_bruta'              THEN 1 ELSE 0 END) AS entrega_bruta,
                SUM(CASE WHEN tipo = 'devolucion'                 THEN 1 ELSE 0 END) AS devolucion,
                SUM(CASE WHEN tipo = 'venta_bruta_fina'           THEN 1 ELSE 0 END) AS venta_bruta_fina,
                SUM(CASE WHEN tipo = 'canc_r_fina_sin_venta'      THEN 1 ELSE 0 END) AS canc_r_fina_sin_venta,
                SUM(CASE WHEN tipo = 'canc_r_fina_sin_app'        THEN 1 ELSE 0 END) AS canc_r_fina_sin_app,
                SUM(CASE WHEN tipo = 'canc_r_fina_sin_app_con_ho' THEN 1 ELSE 0 END) AS canc_r_fina_sin_app_con_ho,
                SUM(CASE WHEN tipo = 'canc_r_fina_sin_ho'         THEN 1 ELSE 0 END) AS canc_r_fina_sin_ho,
                SUM(CASE WHEN tipo = 'cancelacion_v_ca'           THEN 1 ELSE 0 END) AS cancelacion_v_ca,
                SUM(CASE WHEN tipo = 'devolucion_ca'               THEN 1 ELSE 0 END) AS devolucion_ca,
                SUM(CASE WHEN tipo = 'entrega_bruta'
                          AND financing_provider IN ({KC_PROVIDERS})
                          AND metodo_de_pago = 'Financing' THEN 1 ELSE 0 END) AS entrega_kc,
                SUM(CASE WHEN tipo = 'devolucion_kc'      THEN 1 ELSE 0 END) AS devolucion_kc,
                SUM(CASE WHEN tipo = 'venta_bruta'
                          AND financing_provider IN ({KC_PROVIDERS})
                          AND metodo_de_pago = 'Financing' THEN 1 ELSE 0 END) AS venta_kc
            FROM filtered
            GROUP BY 1
        )
        SELECT
            fecha,
            reserva_bruta,
            reserva_neta,
            hand_off,
            aprobacion,
            cancelacion_r,
            venta_bruta,
            cancelacion_v,
            venta_bruta - cancelacion_v                                                       AS venta_neta,
            entrega_bruta,
            devolucion,
            entrega_bruta - devolucion                                                        AS entrega_neta,
            ROUND(100.0 * venta_bruta / NULLIF(venta_bruta + cancelacion_r, 0), 1)           AS str,
            -- CRs corregidos
            ROUND(100.0 * venta_bruta_fina /
                  NULLIF(venta_bruta_fina + canc_r_fina_sin_venta, 0), 1)                    AS cr_app_venta,
            ROUND(100.0 * aprobacion /
                  NULLIF(aprobacion + canc_r_fina_sin_app, 0), 1)                            AS cr_res_app,
            ROUND(100.0 * aprobacion /
                  NULLIF(aprobacion + canc_r_fina_sin_app_con_ho, 0), 1)                     AS cr_ho_app,
            ROUND(100.0 * hand_off /
                  NULLIF(hand_off + canc_r_fina_sin_ho, 0), 1)                               AS cr_res_ho,
            ROUND(100.0 * cancelacion_v / NULLIF(venta_bruta, 0), 1)                         AS pct_canc_v_bruta,
            ROUND(100.0 * (cancelacion_v - cancelacion_v_ca) / NULLIF(venta_bruta, 0), 1)    AS pct_canc_v_neta,
            ROUND(100.0 * devolucion / NULLIF(entrega_bruta, 0), 1)                          AS pct_dev_bruta,
            ROUND(100.0 * (devolucion - devolucion_ca) / NULLIF(entrega_bruta, 0), 1)         AS pct_dev_neta,
            ROUND(100.0 * (entrega_kc - devolucion_kc) / NULLIF(entrega_bruta - devolucion, 0), 1) AS p_kuna_entrega_neta,
            ROUND(100.0 * venta_kc   / NULLIF(venta_bruta, 0), 1)                            AS p_kuna_venta_bruta
        FROM grouped
        ORDER BY fecha
        """
        return run_query(sql)

    with st.spinner("Cargando Summary…"):
        df_sum = get_summary(af["start"], af["end"], af["groupby"], af["conds"])

    if df_sum.empty:
        st.warning("Sin datos para el periodo seleccionado.")
    else:
        # Pivot: rows = metrics, columns = dates
        df_sum["fecha_label"] = df_sum["fecha"].apply(
            lambda d: fmt_date_col(af["groupby"], d)
        )
        cols_order = df_sum["fecha_label"].tolist()

        METRICS = [
            ("Reserva Bruta",          "reserva_bruta",        "int",  None),
            ("Reserva Neta",           "reserva_neta",         "int",  None),
            ("Hand Off",               "hand_off",             "int",  None),
            ("Aprobacion",             "aprobacion",           "int",  None),
            ("Cancelacion R",          "cancelacion_r",        "int",  None),
            ("Venta Bruta",            "venta_bruta",          "int",  None),
            ("Venta Neta",             "venta_neta",           "int",  None),
            ("Cancelacion V",          "cancelacion_v",        "int",  None),
            ("Entrega Bruta",          "entrega_bruta",        "int",  None),
            ("Entrega Neta",           "entrega_neta",         "int",  None),
            ("Devolucion",             "devolucion",           "int",  None),
            ("STR",                    "str",                  "pct",  None),
            ("CR App-Venta",           "cr_app_venta",         "pct",  None),
            ("CR Res - App",           "cr_res_app",           "pct",  None),
            ("CR HO-App",              "cr_ho_app",            "pct",  None),
            ("CR Res - HO",            "cr_res_ho",            "pct",  None),
            ("%Cancelacion V. Bruta",  "pct_canc_v_bruta",     "pct",  None),
            ("%Cancelacion V. Neta",   "pct_canc_v_neta",      "pct",  None),
            ("%Devolucion Bruta",      "pct_dev_bruta",        "pct",  None),
            ("%Devolucion Neta",       "pct_dev_neta",         "pct",  None),
            ("P. Kuna (a Entrega Neta)","p_kuna_entrega_neta", "pct",  None),
            ("P. Kuna (a Venta B.)",   "p_kuna_venta_bruta",   "pct",  None),
        ]

        rows = []
        for label, col, fmt, _ in METRICS:
            row = {"Métrica": label}
            for _, r in df_sum.iterrows():
                val = r.get(col)
                if fmt == "int":
                    row[r["fecha_label"]] = "" if pd.isna(val) else f"{int(val):,}"
                else:
                    row[r["fecha_label"]] = "" if pd.isna(val) else f"{val:.1f}%"
            rows.append(row)

        df_pivot = pd.DataFrame(rows).set_index("Métrica")
        # Ensure column order
        df_pivot = df_pivot[[c for c in cols_order if c in df_pivot.columns]]

        st.markdown("#### Summary")
        st.dataframe(df_pivot, use_container_width=True, height=700)

# ════════════════════════════════════════════════════════════════════════════
# TAB: SHARE
# ════════════════════════════════════════════════════════════════════════════
with tab_share:
    @st.cache_data(ttl=300)
    def get_share_data(start, end, groupby, conds, var1):
        date_expr = date_trunc_expr(groupby)
        needs_vel = var1 in ("stock_hub_velocity", "stock_region_velocity")
        vel_cte     = """vel AS (
            SELECT bk_stock, inv_date, stock_hub, stock_region,
                   ROW_NUMBER() OVER (PARTITION BY bk_stock ORDER BY inv_date DESC) AS rn_vel
            FROM serving.dl_catalog_inventory_velocity
            WHERE country_iso = 'MX'
            GROUP BY 1, 2, 3, 4
        ),
        """ if needs_vel else ""
        vel_cols    = """,
                   COALESCE(civ0.stock_hub,    civ1.stock_hub,    civ2.stock_hub)    AS stock_hub_velocity,
                   COALESCE(civ0.stock_region, civ1.stock_region, civ2.stock_region) AS stock_region_velocity""" if needs_vel else ""
        vel_stock   = ", t.stock" if needs_vel else ""
        vel_joins   = """
            LEFT JOIN vel civ0 ON civ0.bk_stock = t.stock AND civ0.inv_date = t.fecha_reserva::date
            LEFT JOIN vel civ1 ON civ1.bk_stock = t.stock AND civ1.inv_date = (t.fecha_reserva::date - 1)
            LEFT JOIN vel civ2 ON civ2.bk_stock = t.stock AND civ2.rn_vel = 1""" if needs_vel else ""
        sql = f"""
        WITH {vel_cte}bh AS (
            SELECT t.id, t.fecha_reserva, t.fecha_origen, t.fecha_handoff, t.fecha_aprobacion,
                   t.fecha_cancelacion_reserva, t.fecha_venta_declarada, t.fecha_cancelacion_venta,
                   t.fecha_entrega, t.devolucion_date, t.b2b, t.trade_in, t.metodo_de_pago,
                   t.financing_provider, t.reservation_hub_name, t.perfil, t.tipo_de_auto,
                   t.estimate_flag,
                   hh.hub_homologado AS res_hub_homologado,
                   hh.region AS res_region{vel_cols}
            FROM (
                SELECT id, fecha_reserva, fecha_origen, fecha_handoff, fecha_aprobacion,
                       fecha_cancelacion_reserva, fecha_venta_declarada, fecha_cancelacion_venta,
                       fecha_entrega, devolucion_date, b2b, trade_in, metodo_de_pago,
                       financing_provider, reservation_hub_name, perfil, tipo_de_auto,
                       estimate_flag{vel_stock}, booking_creation_date,
                       ROW_NUMBER() OVER (PARTITION BY id ORDER BY booking_creation_date) AS rn
                FROM serving.bookings_history
            ) t
            LEFT JOIN playground.hubs_homologados hh
                ON UPPER(TRIM(t.reservation_hub_name)) = UPPER(TRIM(hh.hub)){vel_joins}
            WHERE t.rn = 1
        ),
        eventos AS (
            SELECT id, fecha_reserva AS fecha_evento, 'reserva_bruta' AS tipo,
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto,
                   {var1} AS var1
            FROM bh
            WHERE fecha_reserva IS NOT NULL
            UNION ALL
            SELECT id, fecha_origen, 'reserva_neta',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto,
                   {var1}
            FROM bh
            WHERE fecha_origen IS NOT NULL
            UNION ALL
            SELECT id, fecha_cancelacion_reserva, 'cancelacion_r',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto,
                   {var1}
            FROM bh
            WHERE fecha_cancelacion_reserva IS NOT NULL AND estimate_flag = 1
            UNION ALL
            SELECT id, fecha_venta_declarada, 'venta_bruta',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto,
                   {var1}
            FROM bh
            WHERE fecha_venta_declarada IS NOT NULL
            UNION ALL
            SELECT id, fecha_cancelacion_venta, 'cancelacion_v',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto,
                   {var1}
            FROM bh
            WHERE fecha_cancelacion_venta IS NOT NULL
              AND fecha_entrega IS NULL
            UNION ALL
            SELECT id, fecha_entrega, 'entrega_bruta',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto,
                   {var1}
            FROM bh
            WHERE fecha_entrega IS NOT NULL
            UNION ALL
            SELECT id, devolucion_date, 'devolucion',
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto,
                   {var1}
            FROM bh
            WHERE devolucion_date IS NOT NULL
        ),
        filtered AS (
            SELECT * FROM eventos
            WHERE fecha_evento::date BETWEEN '{start}' AND '{end}'
            {conds}
        )
        SELECT
            tipo,
            COALESCE(var1::varchar, 'NULL') AS var1,
            {date_expr} AS fecha,
            COUNT(id) AS cnt
        FROM filtered
        GROUP BY 1, 2, 3
        ORDER BY tipo, var1, fecha
        """
        return run_query(sql)

    var1_key = st.selectbox(
        "Variable 1",
        list(VAR1_OPTIONS.keys()),
        format_func=lambda x: VAR1_OPTIONS[x][0],
        key="share_var1",
    )
    var1_sql   = VAR1_OPTIONS[var1_key][1]
    var1_label = VAR1_OPTIONS[var1_key][0]

    with st.spinner("Cargando Share…"):
        df_share_raw = get_share_data(
            af["start"], af["end"], af["groupby"], af["conds"], var1_sql
        )

    if df_share_raw.empty:
        st.warning("Sin datos.")
    else:
        df_share_raw["fecha_label"] = df_share_raw["fecha"].apply(
            lambda d: fmt_date_col(af["groupby"], d)
        )
        cols_order_sh = sorted(df_share_raw["fecha_label"].unique().tolist())

        SHARE_METRICS = [
            ("Reserva Bruta",  "reserva_bruta"),
            ("Reserva Neta",   "reserva_neta"),
            ("Cancelacion R",  "cancelacion_r"),
            ("Venta Bruta",    "venta_bruta"),
            ("Cancelacion V",  "cancelacion_v"),
            ("Entrega Bruta",  "entrega_bruta"),
            ("Devolucion",     "devolucion"),
        ]

        st.markdown(f"#### Share por **{var1_label}**")

        for metric_label, tipo_val in SHARE_METRICS:
            df_m = df_share_raw[df_share_raw["tipo"] == tipo_val].copy()
            if df_m.empty:
                continue

            # Pivot: rows=var1, cols=fecha
            piv = df_m.pivot_table(
                index="var1", columns="fecha_label", values="cnt",
                aggfunc="sum", fill_value=0
            )
            # Reorder columns
            piv = piv[[c for c in cols_order_sh if c in piv.columns]]

            # Compute share %
            col_totals = piv.sum(axis=0)
            piv_pct = piv.div(col_totals, axis=1).mul(100).round(1)
            piv_pct = piv_pct.applymap(lambda v: f"{v:.1f}%" if not pd.isna(v) else "")

            st.markdown(f"**% {metric_label}**")
            st.dataframe(piv_pct, use_container_width=True)
            st.markdown("---")

# ════════════════════════════════════════════════════════════════════════════
# TAB: SLA's
# ════════════════════════════════════════════════════════════════════════════
with tab_sla:
    @st.cache_data(ttl=300)
    def get_sla_data(start, end, groupby, conds):
        date_expr = date_trunc_expr(groupby, "fecha_reserva")
        sql = f"""
        WITH bh AS (
            SELECT id, fecha_reserva, fecha_handoff, fecha_aprobacion,
                   fecha_cancelacion_reserva, fecha_venta_declarada, fecha_entrega,
                   b2b, trade_in, metodo_de_pago, financing_provider,
                   reservation_hub_name, perfil, tipo_de_auto, estimate_flag
            FROM (
                SELECT id, fecha_reserva, fecha_handoff, fecha_aprobacion,
                       fecha_cancelacion_reserva, fecha_venta_declarada, fecha_entrega,
                       b2b, trade_in, metodo_de_pago, financing_provider,
                       reservation_hub_name, perfil, tipo_de_auto, estimate_flag,
                       booking_creation_date,
                       ROW_NUMBER() OVER (PARTITION BY id ORDER BY booking_creation_date) AS rn
                FROM serving.bookings_history
            ) t WHERE rn = 1
        )
        SELECT
            {date_expr} AS fecha,
            ROUND(AVG(CASE WHEN metodo_de_pago = 'Financing' AND estimate_flag = 1
                      THEN DATEDIFF('day', fecha_reserva, fecha_handoff) END), 1)      AS sla_res_ho,
            ROUND(AVG(CASE WHEN metodo_de_pago = 'Financing' AND estimate_flag = 1
                      THEN DATEDIFF('day', fecha_reserva, fecha_aprobacion) END), 1)   AS sla_res_aprobacion,
            ROUND(AVG(DATEDIFF('day', fecha_reserva, fecha_venta_declarada)), 1)   AS sla_res_venta,
            ROUND(AVG(DATEDIFF('day', fecha_venta_declarada, fecha_entrega)), 1)   AS sla_venta_entrega,
            ROUND(AVG(CASE WHEN fecha_cancelacion_reserva IS NOT NULL AND fecha_venta_declarada IS NULL
                      THEN DATEDIFF('day', fecha_reserva, fecha_cancelacion_reserva) END), 1) AS sla_res_canc_sin_venta,
            ROUND(AVG(CASE WHEN fecha_cancelacion_reserva IS NOT NULL AND fecha_handoff IS NULL
                      THEN DATEDIFF('day', fecha_reserva, fecha_cancelacion_reserva) END), 1) AS sla_res_canc_sin_ho,
            ROUND(AVG(CASE WHEN fecha_cancelacion_reserva IS NOT NULL
                           AND fecha_handoff IS NOT NULL AND fecha_aprobacion IS NULL
                      THEN DATEDIFF('day', fecha_reserva, fecha_cancelacion_reserva) END), 1) AS sla_ho_canc_sin_app,
            ROUND(AVG(DATEDIFF('day', fecha_reserva, fecha_entrega)), 1)           AS sla_compra_entrega
        FROM bh
        WHERE fecha_reserva::date BETWEEN '{start}' AND '{end}'
        {conds}
        GROUP BY 1
        ORDER BY 1
        """
        return run_query(sql)

    with st.spinner("Cargando SLA's…"):
        df_sla = get_sla_data(af["start"], af["end"], af["groupby"], af["conds"])

    if df_sla.empty:
        st.warning("Sin datos.")
    else:
        df_sla["fecha_label"] = df_sla["fecha"].apply(lambda d: fmt_date_col(af["groupby"], d))

        SLA_METRICS = [
            ("SLA Reserva a HO",                "sla_res_ho"),
            ("SLA Reserva a Aprobacion",         "sla_res_aprobacion"),
            ("SLA Reserva a Ventas declarada",   "sla_res_venta"),
            ("SLA Venta Declarada a Entrega",    "sla_venta_entrega"),
            ("SLA Reserva a Cancelacion sin Ve.","sla_res_canc_sin_venta"),
            ("SLA Reserva a Cancelacion sin HO", "sla_res_canc_sin_ho"),
            ("SLA Reserva cancelada HO sin App", "sla_ho_canc_sin_app"),
            ("SLA Compra a Entrega",             "sla_compra_entrega"),
        ]

        rows_sla = []
        for label, col in SLA_METRICS:
            row = {"SLA": label}
            for _, r in df_sla.iterrows():
                val = r.get(col)
                row[r["fecha_label"]] = "" if pd.isna(val) else f"{val:.1f}"
            rows_sla.append(row)

        df_sla_pivot = pd.DataFrame(rows_sla).set_index("SLA")
        cols_sla = df_sla["fecha_label"].tolist()
        df_sla_pivot = df_sla_pivot[[c for c in cols_sla if c in df_sla_pivot.columns]]

        st.markdown("#### SLA's (días promedio)")
        st.dataframe(df_sla_pivot, use_container_width=True)

# ════════════════════════════════════════════════════════════════════════════
# TAB: PIPE POR ETAPA
# ════════════════════════════════════════════════════════════════════════════
with tab_pipe:
    st.info("El Pipe por Etapa muestra reservas y ventas ACTIVAS al día de hoy, agrupadas por días en etapa actual.")

    @st.cache_data(ttl=300)
    def get_pipe(conds):
        base_conds = conds if conds else ""
        sql = f"""
        WITH activos AS (
            SELECT
                id,
                fecha_reserva,
                fecha_handoff,
                fecha_aprobacion,
                fecha_venta_declarada,
                fecha_cancelacion_reserva,
                fecha_cancelacion_venta,
                fecha_entrega,
                metodo_de_pago,
                financing_provider,
                b2b,
                trade_in,
                reservation_hub_name,
                perfil,
                tipo_de_auto,
                CASE
                    WHEN fecha_venta_declarada IS NOT NULL
                         AND fecha_cancelacion_venta IS NULL
                         AND fecha_entrega IS NULL
                    THEN 'Venta Activa'
                    WHEN fecha_reserva IS NOT NULL
                         AND fecha_cancelacion_reserva IS NULL
                         AND fecha_venta_declarada IS NULL
                         AND metodo_de_pago = 'Cash payment'
                    THEN 'Reserva Activa Cash BM'
                    WHEN fecha_reserva IS NOT NULL
                         AND fecha_cancelacion_reserva IS NULL
                         AND fecha_venta_declarada IS NULL
                         AND metodo_de_pago = 'Financing'
                    THEN 'Reserva Activa Fin BM'
                    WHEN fecha_reserva IS NOT NULL
                         AND fecha_cancelacion_reserva IS NULL
                         AND fecha_venta_declarada IS NULL
                         AND fecha_handoff IS NULL
                    THEN 'Reserva Activa sin HO'
                    WHEN fecha_reserva IS NOT NULL
                         AND fecha_cancelacion_reserva IS NULL
                         AND fecha_venta_declarada IS NULL
                         AND fecha_aprobacion IS NULL
                    THEN 'Reserva Activa sin App'
                END AS etapa,
                CASE
                    WHEN fecha_venta_declarada IS NOT NULL
                         AND fecha_cancelacion_venta IS NULL
                         AND fecha_entrega IS NULL
                    THEN DATEDIFF('day', fecha_venta_declarada, CURRENT_DATE)
                    ELSE DATEDIFF('day', fecha_reserva, CURRENT_DATE)
                END AS dias_en_etapa
            FROM serving.bookings_history
            WHERE (
                    (fecha_venta_declarada IS NOT NULL AND fecha_cancelacion_venta IS NULL AND fecha_entrega IS NULL)
                 OR (fecha_reserva IS NOT NULL AND fecha_cancelacion_reserva IS NULL AND fecha_venta_declarada IS NULL)
                  )
            {base_conds}
        )
        SELECT
            etapa,
            SUM(CASE WHEN dias_en_etapa = 0 THEN 1 ELSE 0 END)          AS d0,
            SUM(CASE WHEN dias_en_etapa = 1 THEN 1 ELSE 0 END)          AS d1,
            SUM(CASE WHEN dias_en_etapa = 2 THEN 1 ELSE 0 END)          AS d2,
            SUM(CASE WHEN dias_en_etapa = 3 THEN 1 ELSE 0 END)          AS d3,
            SUM(CASE WHEN dias_en_etapa = 4 THEN 1 ELSE 0 END)          AS d4,
            SUM(CASE WHEN dias_en_etapa BETWEEN 5 AND 10 THEN 1 ELSE 0 END) AS d5_10,
            SUM(CASE WHEN dias_en_etapa BETWEEN 11 AND 15 THEN 1 ELSE 0 END) AS d11_15,
            SUM(CASE WHEN dias_en_etapa BETWEEN 16 AND 30 THEN 1 ELSE 0 END) AS d16_30,
            SUM(CASE WHEN dias_en_etapa > 30 THEN 1 ELSE 0 END)         AS d_30plus,
            COUNT(id)                                                    AS total
        FROM activos
        WHERE etapa IS NOT NULL
        GROUP BY 1
        ORDER BY
            CASE etapa
                WHEN 'Venta Activa' THEN 1
                WHEN 'Reserva Activa Cash BM' THEN 2
                WHEN 'Reserva Activa sin HO' THEN 3
                WHEN 'Reserva Activa Fin BM' THEN 4
                WHEN 'Reserva Activa sin App' THEN 5
                ELSE 6
            END
        """
        return run_query(sql)

    with st.spinner("Cargando Pipe…"):
        df_pipe = get_pipe(af["conds"])

    if df_pipe.empty:
        st.warning("Sin datos.")
    else:
        df_pipe.columns = ["Etapa", "0", "1", "2", "3", "4", "5-10", "11-15", "16-30", ">30", "Total"]
        df_pipe = df_pipe.set_index("Etapa")
        st.markdown("#### Pipe por Etapa (activos hoy · días en etapa actual)")
        st.dataframe(df_pipe, use_container_width=True)

# ════════════════════════════════════════════════════════════════════════════
# TAB: DETALLE B2C
# ════════════════════════════════════════════════════════════════════════════
with tab_detalle:
    st.markdown("#### Detalle de Transacciones B2C")
    st.caption("Nota: Al seleccionar RESERVAS CANCELADAS considera únicamente estimate_flag = 1")

    col_tipo, col_lim = st.columns([2, 1])
    with col_tipo:
        tipo_tx = st.selectbox(
            "Tipo de Transacción",
            [
                "RESERVA BRUTA",
                "VENTA BRUTA",
                "ENTREGA BRUTA",
                "RESERVAS CANCELADAS",
                "VENTAS CANCELADAS",
            ],
        )
    with col_lim:
        limite = st.number_input("Máx filas", min_value=100, max_value=5000, value=500, step=100)

    tipo_map = {
        "RESERVA BRUTA":       ("fecha_reserva", ""),
        "VENTA BRUTA":         ("fecha_venta_declarada", ""),
        "ENTREGA BRUTA":       ("fecha_entrega", ""),
        "RESERVAS CANCELADAS": ("fecha_cancelacion_reserva", "AND estimate_flag = 1"),
        "VENTAS CANCELADAS":   ("fecha_cancelacion_venta", ""),
    }
    fecha_col, extra_cond = tipo_map[tipo_tx]

    @st.cache_data(ttl=300)
    def get_detalle(start, end, fecha_col, extra, conds, limit):
        sql = f"""
        SELECT
            {fecha_col}::date                           AS fecha_r,
            opportunity_id                              AS opportunity,
            {region_case('reservation_hub_name')}       AS region,
            reservation_hub_name                        AS hub_reserva,
            stock                                       AS prom_stock,
            email,
            metodo_de_pago,
            financing_provider                          AS banco,
            b2b,
            trade_in,
            perfil,
            profile_2,
            estimate_flag,
            tipo_de_auto
        FROM serving.bookings_history
        WHERE {fecha_col}::date BETWEEN '{start}' AND '{end}'
          {extra}
          {conds}
        ORDER BY {fecha_col} DESC
        LIMIT {limit}
        """
        return run_query(sql)

    with st.spinner("Cargando detalle…"):
        df_det = get_detalle(af["start"], af["end"], fecha_col, extra_cond, af["conds"], limite)

    if df_det.empty:
        st.warning("Sin datos para el periodo y filtros seleccionados.")
    else:
        st.caption(f"Mostrando {len(df_det):,} registros · Tipo: **{tipo_tx}**")
        st.dataframe(df_det, use_container_width=True, height=500)

        csv = df_det.to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Descargar CSV",
            data=csv,
            file_name=f"detalle_{tipo_tx.lower().replace(' ', '_')}_{start_date}_{end_date}.csv",
            mime="text/csv",
        )

# ════════════════════════════════════════════════════════════════════════════
# TAB: PREGUNTAS (Lenguaje Natural → SQL → Resultado)
# ════════════════════════════════════════════════════════════════════════════
_SYSTEM_PROMPT = """Eres un asistente de análisis de datos para Kavak México.
Tienes acceso a las siguientes tablas en Amazon Redshift:

## serving.bookings_history
Todas las transacciones de ventas/reservas. Campos clave:
- id: ID del booking (deduplicar: ROW_NUMBER() OVER (PARTITION BY id ORDER BY booking_creation_date) = 1)
- stock: stock_id del auto
- email: email del cliente
- b2b: 0=retail, 1=B2B/wholesale
- trade_in: true/false
- metodo_de_pago: 'Financing' o 'Cash payment'
- financing_provider: banco financiador. KC = 'KUNA OD','KAVAK FINANCIAMIENTO','Kavak Capital'
- reservation_hub_name: hub donde se reservó
- region: región geográfica del hub
- perfil: perfil del cliente
- tipo_de_auto: tipo de auto
- estimate_flag: 1=con estimate
- fecha_reserva → Reserva Bruta
- fecha_origen → Reserva Neta
- fecha_handoff → Hand Off (SOLO Financing + estimate_flag=1)
- fecha_aprobacion → Aprobacion (SOLO Financing + estimate_flag=1)
- fecha_venta_declarada → Venta Bruta
- fecha_entrega → Entrega Bruta
- fecha_cancelacion_reserva → Cancelacion R (siempre con estimate_flag=1)
- fecha_cancelacion_venta → Cancelacion V (solo cuando fecha_entrega IS NULL)
- devolucion_date → Devolucion
- opportunity_id: ID de oportunidad Salesforce
- booking_creation_date: fecha de creación del booking

## serving.dl_catalog_inventory_velocity
Inventario diario (una fila por auto por día). Campos clave:
- bk_stock, inv_date (usar CURRENT_DATE-1 para hoy), real_published_price, full_market_price
- pix (precio Kavak / precio mercado), aging (días desde compra), car_margin
- flag_crab_car=0 (SIEMPRE filtrar), flag_published=1 (publicados)
- roll_07d_vips, roll_07d_lead_lead, stock_hub, country_iso='MX'

## playground.hub_visits_conversion_bookings
Visitas a hubs físicos. Campos clave:
- fecha_registro, hub, email, booking_transaction_id (NULL si no reservó), id_record
- reservas: reservas generadas por visitantes al hub
V2B = COUNT(DISTINCT booking_transaction_id WHERE IS NOT NULL) / reservas brutas retail * 100

## Reglas importantes
1. Retail = b2b = 0. B2B/wholesale = b2b = 1
2. Deduplicar bookings_history con ROW_NUMBER() OVER (PARTITION BY id ORDER BY booking_creation_date)=1
3. STR = venta_bruta / (venta_bruta + cancelacion_r)
4. Para inventario: inv_date = CURRENT_DATE-1 AND flag_crab_car=0 AND country_iso='MX'
5. Evitar división por cero: NULLIF(denominador, 0)
6. Para V2B usar playground.hub_visits_conversion_bookings
7. Periodos: CURRENT_DATE-1=ayer, DATE_TRUNC('week', CURRENT_DATE) =inicio semana actual,
   DATE_TRUNC('month', CURRENT_DATE)=inicio mes actual

## Formato de respuesta (JSON estricto)
Responde SIEMPRE con JSON válido con esta estructura exacta:
{
  "needs_sql": true,
  "sql": "SELECT ...",
  "explanation": "Descripción breve de la query"
}
Si la pregunta es conceptual y no requiere datos:
{
  "needs_sql": false,
  "sql": null,
  "explanation": "Respuesta directa"
}
El SQL debe ser válido para Amazon Redshift. Responde en español.
"""

with tab_preguntas:
    # ── Contexto del schema para el modelo ──────────────────────────────────
    _SCHEMA = """
Eres un asistente experto en SQL para Amazon Redshift. Conviertes preguntas en español a SQL válido.

Tabla principal: serving.bookings_history
Columnas disponibles:
- id: ID del booking/reserva
- email: email del cliente
- stock: stock_id del auto
- fecha_reserva: timestamp de cuando se hizo la reserva
- fecha_origen: fecha neta de la reserva
- fecha_venta_declarada: timestamp de cuando se declaró la venta (venta bruta)
- fecha_cancelacion_reserva: timestamp de cancelación de reserva
- fecha_cancelacion_venta: timestamp de cancelación de venta
- fecha_entrega: timestamp de entrega del auto al cliente
- fecha_handoff: timestamp de hand off (solo financiamiento)
- fecha_aprobacion: timestamp de aprobación bancaria (solo financiamiento)
- devolucion_date: timestamp de devolución
- b2b: INTEGER — 0 = retail (contado o financiamiento), 1 = B2B/wholesale
- metodo_de_pago: 'Cash payment' (contado) o 'Financing' (financiamiento)
- financing_provider: banco financiero (ej: 'BBVA', 'Santander', 'HSBC')
- reservation_hub_name: nombre del hub físico donde se hizo la reserva
- region (columna derivada, usar CASE): CASE WHEN reservation_hub_name ILIKE 'CDMX%' OR reservation_hub_name ILIKE 'EDOMEX%' THEN 'CDMX/EDOMEX' WHEN reservation_hub_name ILIKE 'GDL%' THEN 'Guadalajara' WHEN reservation_hub_name ILIKE 'MTY%' OR reservation_hub_name ILIKE 'MONTERREY%' THEN 'Monterrey' WHEN reservation_hub_name ILIKE 'PUE%' THEN 'Puebla' WHEN reservation_hub_name ILIKE 'CUE%' THEN 'Cuernavaca' WHEN reservation_hub_name ILIKE 'QRO%' OR reservation_hub_name ILIKE 'QUER%' THEN 'Queretaro' ELSE 'Otro' END
- perfil: perfil del cliente
- tipo_de_auto: tipo de auto (SUV, Sedan, Hatchback, etc.)
- trade_in: boolean, true si el cliente entregó su auto
- estimate_flag: 1 si aplica para métricas de financiamiento
- booking_creation_date: fecha de creación

Reglas de negocio:
- "reservas brutas" = COUNT(*) WHERE fecha_reserva en el período
- "ventas brutas" = COUNT(*) WHERE fecha_venta_declarada en el período
- "ventas netas" = ventas brutas - cancelaciones de venta
- "entregas brutas" = COUNT(*) WHERE fecha_entrega en el período
- "cancelaciones de reserva" = WHERE fecha_cancelacion_reserva IS NOT NULL AND estimate_flag = 1
- "cancelaciones de venta" = WHERE fecha_cancelacion_venta IS NOT NULL AND fecha_entrega IS NULL
- STR = ventas_brutas / (ventas_brutas + cancelaciones_reserva) * 100
- "contado" = metodo_de_pago = 'Cash payment'
- "financiamiento" = metodo_de_pago = 'Financing'
- "retail" = b2b = 0
- "B2B" o "wholesale" = b2b = 1
- Siempre usar ::date para castear fechas en WHERE (ej: fecha_reserva::date)
- Usar CURRENT_DATE para hoy, CURRENT_DATE - 7 para última semana, date_trunc('month', CURRENT_DATE) para inicio del mes
- Usar LIMIT para limitar filas en detalles (máx 5000)
- Sintaxis Redshift/PostgreSQL, NO usar TOP

IMPORTANTE: Responde ÚNICAMENTE con el SQL listo para ejecutar. Sin explicaciones, sin markdown, sin bloques de código, sin comillas al inicio.
"""

    _api_key = os.environ.get("ANTHROPIC_API_KEY", "")

    st.markdown("#### 💬 Preguntas")
    st.caption("Escribe cualquier pregunta sobre ventas, reservas, entregas o cancelaciones.")

    pregunta = st.text_area(
        "¿Qué quieres saber?",
        placeholder='Ej: "¿Cuántas reservas hubo en cada hub esta semana?" o "Dame las ventas de enero agrupadas por método de pago"',
        height=80,
        label_visibility="collapsed",
    )

    col_ask, col_tip = st.columns([1, 4])
    with col_ask:
        btn_preguntar = st.button("🔍 Preguntar", type="primary", use_container_width=True, disabled=not _api_key)

    if not _api_key:
        st.info("⏳ Funcionalidad disponible en cuanto se configure la API key. Escribe tu pregunta y pronto podrás ejecutarla.")

    if btn_preguntar and pregunta.strip():
        # ── 1. Generar SQL con Claude ────────────────────────────────────────
        with st.spinner("Interpretando pregunta…"):
            try:
                import anthropic as _ant
                _client = _ant.Anthropic(api_key=_api_key)
                _resp = _client.messages.create(
                    model="claude-haiku-4-5-20251001",
                    max_tokens=1024,
                    messages=[{"role": "user", "content": f"{_SCHEMA}\n\nPregunta: {pregunta}"}],
                )
                sql_generado = _resp.content[0].text.strip()
                # limpiar si el modelo envuelve en ```
                if sql_generado.startswith("```"):
                    sql_generado = sql_generado.split("```")[1]
                    if sql_generado.lower().startswith("sql"):
                        sql_generado = sql_generado[3:]
                sql_generado = sql_generado.strip()
            except Exception as e:
                st.error(f"Error al interpretar la pregunta: {e}")
                sql_generado = None

        if sql_generado:
            with st.expander("🔧 SQL generado", expanded=False):
                st.code(sql_generado, language="sql")

            # ── 2. Ejecutar en Redshift ──────────────────────────────────────
            with st.spinner("Consultando Redshift…"):
                try:
                    df_q = run_query(sql_generado)
                except Exception as e:
                    st.error(f"Error ejecutando la consulta: {e}")
                    df_q = None

            if df_q is not None:
                if df_q.empty:
                    st.info("La consulta no devolvió resultados.")
                else:
                    st.success(f"{len(df_q):,} registros")
                    st.dataframe(df_q, use_container_width=True,
                                 height=min(500, 60 + len(df_q) * 35))
                    _csv = df_q.to_csv(index=False).encode("utf-8")
                    _fname = pregunta[:40].lower().replace(" ", "_").translate(
                        str.maketrans("", "", "¿?¡!,.")
                    ) + ".csv"
                    st.download_button("⬇️ Descargar CSV", data=_csv,
                                       file_name=_fname, mime="text/csv")

# ════════════════════════════════════════════════════════════════════════════
# TAB: V2B (Visit to Booking)
# ════════════════════════════════════════════════════════════════════════════
with tab_v2b:
    st.info(
        "**V2B = Reservas Found / Visitas Convertibles**  \n"
        "Reservas Found: atribuidas a un hub+agente con visita encontrada (`flag_not_found = 0`).  \n"
        "Visitas Convertibles: 1 visita por email+hub+día donde `convertible = 1`."
    )

    @st.cache_data(ttl=300)
    def get_v2b_series(start, end, groupby):
        sql = f"""
        WITH visitas_dedup AS (
            -- 1 visita por email + hub + día (excluye emails NULL)
            SELECT
                email,
                CASE WHEN UPPER(TRIM(hub)) = 'HQ GDL' THEN 'MIDTOWN' ELSE hub END AS hub_norm,
                fecha_registro::date AS fecha_visita,
                MAX(convertible)               AS convertible,
                MAX(nueva_categoria_de_visita) AS categoria_visita
            FROM playground.hub_visits_conversion_bookings
            WHERE fecha_registro::date BETWEEN '{start}' AND '{end}'
              AND email IS NOT NULL
            GROUP BY 1, 2, 3
        ),
        visitas_agg AS (
            -- re-dedup tras merger de hubs (por si mismo email visitó MIDTOWN y HQ GDL el mismo día)
            SELECT
                email, fecha_visita, hub_norm,
                MAX(convertible) AS convertible
            FROM visitas_dedup
            GROUP BY 1, 2, 3
        ),
        visitas_serie AS (
            SELECT
                DATE_TRUNC('{groupby}', fecha_visita) AS fecha,
                COUNT(*)                                           AS visitas_totales,
                SUM(CASE WHEN convertible = 1 THEN 1 ELSE 0 END) AS visitas_convertibles,
                SUM(CASE WHEN convertible = 0 THEN 1 ELSE 0 END) AS visitas_no_convertibles
            FROM visitas_agg
            GROUP BY 1
        ),
        reservas_agg AS (
            SELECT
                DATE_TRUNC('{groupby}', fecha_registro) AS fecha,
                COUNT(DISTINCT booking_transaction_id)                                        AS reservas_totales,
                COUNT(DISTINCT CASE WHEN flag_not_found = 0 THEN booking_transaction_id END) AS reservas_found
            FROM playground.hub_visits_conversion_bookings
            WHERE fecha_registro::date BETWEEN '{start}' AND '{end}'
              AND booking_transaction_id IS NOT NULL
            GROUP BY 1
        )
        SELECT
            v.fecha,
            v.visitas_totales,
            v.visitas_convertibles,
            v.visitas_no_convertibles,
            COALESCE(r.reservas_totales, 0) AS reservas_totales,
            COALESCE(r.reservas_found,   0) AS reservas_found,
            ROUND(100.0 * COALESCE(r.reservas_found, 0) / NULLIF(v.visitas_convertibles, 0), 1) AS v2b_pct
        FROM visitas_serie v
        LEFT JOIN reservas_agg r ON v.fecha = r.fecha
        ORDER BY v.fecha
        """
        return run_query(sql)

    @st.cache_data(ttl=300)
    def get_v2b_by_hub(start, end):
        sql = f"""
        WITH visitas_dedup AS (
            -- 1 visita por email + hub + día (excluye emails NULL, HQ GDL → MIDTOWN)
            SELECT
                email,
                CASE WHEN UPPER(TRIM(hub)) = 'HQ GDL' THEN 'MIDTOWN' ELSE hub END AS hub_norm,
                fecha_registro::date AS fecha_visita,
                MAX(convertible) AS convertible
            FROM playground.hub_visits_conversion_bookings
            WHERE fecha_registro::date BETWEEN '{start}' AND '{end}'
              AND email IS NOT NULL
            GROUP BY 1, 2, 3
        ),
        visitas_agg AS (
            -- re-dedup tras merger de hubs
            SELECT
                hub_norm AS hub,
                COUNT(*)                                           AS visitas_totales,
                SUM(CASE WHEN convertible = 1 THEN 1 ELSE 0 END) AS visitas_convertibles,
                SUM(CASE WHEN convertible = 0 THEN 1 ELSE 0 END) AS visitas_no_convertibles
            FROM (
                SELECT email, fecha_visita, hub_norm, MAX(convertible) AS convertible
                FROM visitas_dedup GROUP BY 1, 2, 3
            ) t
            GROUP BY 1
        ),
        reservas_agg AS (
            SELECT
                CASE WHEN UPPER(TRIM(hub)) = 'HQ GDL' THEN 'MIDTOWN' ELSE hub END AS hub,
                COUNT(DISTINCT booking_transaction_id)                                        AS reservas_totales,
                COUNT(DISTINCT CASE WHEN flag_not_found = 0 THEN booking_transaction_id END) AS reservas_found
            FROM playground.hub_visits_conversion_bookings
            WHERE fecha_registro::date BETWEEN '{start}' AND '{end}'
              AND booking_transaction_id IS NOT NULL
            GROUP BY 1
        )
        SELECT
            v.hub,
            v.visitas_totales,
            v.visitas_convertibles,
            v.visitas_no_convertibles,
            COALESCE(r.reservas_totales, 0) AS reservas_totales,
            COALESCE(r.reservas_found,   0) AS reservas_found,
            ROUND(100.0 * COALESCE(r.reservas_found, 0) / NULLIF(v.visitas_convertibles, 0), 1) AS v2b_pct
        FROM visitas_agg v
        LEFT JOIN reservas_agg r ON v.hub = r.hub
        ORDER BY v.visitas_totales DESC
        """
        return run_query(sql)

    @st.cache_data(ttl=300)
    def get_v2b_by_categoria(start, end):
        sql = f"""
        WITH visitas_dedup AS (
            -- 1 visita por email + hub + día (excluye emails NULL)
            SELECT
                email,
                hub,
                fecha_registro::date AS fecha_visita,
                MAX(convertible)               AS convertible,
                MAX(nueva_categoria_de_visita) AS categoria_visita
            FROM playground.hub_visits_conversion_bookings
            WHERE fecha_registro::date BETWEEN '{start}' AND '{end}'
              AND email IS NOT NULL
            GROUP BY 1, 2, 3
        )
        SELECT
            COALESCE(categoria_visita, 'Sin categoría') AS categoria,
            COUNT(*)                                           AS visitas_totales,
            SUM(CASE WHEN convertible = 1 THEN 1 ELSE 0 END) AS visitas_convertibles,
            SUM(CASE WHEN convertible = 0 THEN 1 ELSE 0 END) AS visitas_no_convertibles
        FROM visitas_dedup
        GROUP BY 1
        ORDER BY visitas_totales DESC
        """
        return run_query(sql)

    with st.spinner("Cargando V2B…"):
        df_v2b_series  = get_v2b_series(af["start"], af["end"], af["groupby"])
        df_v2b_hub     = get_v2b_by_hub(af["start"], af["end"])
        df_v2b_cat     = get_v2b_by_categoria(af["start"], af["end"])

    if df_v2b_series.empty:
        st.warning("Sin datos para el periodo seleccionado.")
    else:
        # ── Serie temporal ──────────────────────────────────────────────────
        df_v2b_series["fecha_label"] = df_v2b_series["fecha"].apply(
            lambda d: fmt_date_col(af["groupby"], d)
        )

        V2B_METRICS = [
            ("Visitas Totales",         "visitas_totales",          "int"),
            ("Visitas Convertibles",    "visitas_convertibles",     "int"),
            ("Visitas No Convertibles", "visitas_no_convertibles",  "int"),
            ("Reservas Totales",        "reservas_totales",         "int"),
            ("Reservas Found",          "reservas_found",           "int"),
            ("V2B %",                   "v2b_pct",                  "pct"),
        ]

        rows_v2b = []
        for label, col, fmt in V2B_METRICS:
            row = {"Métrica": label}
            for _, r in df_v2b_series.iterrows():
                val = r.get(col)
                if fmt == "int":
                    row[r["fecha_label"]] = "" if pd.isna(val) else f"{int(val):,}"
                else:
                    row[r["fecha_label"]] = "" if pd.isna(val) else f"{val:.1f}%"
            rows_v2b.append(row)

        df_v2b_pivot = pd.DataFrame(rows_v2b).set_index("Métrica")
        cols_v2b = df_v2b_series["fecha_label"].tolist()
        df_v2b_pivot = df_v2b_pivot[[c for c in cols_v2b if c in df_v2b_pivot.columns]]

        st.markdown("#### V2B — Serie Temporal")
        st.dataframe(df_v2b_pivot, use_container_width=True)

        st.markdown("---")

        # ── Por Hub ─────────────────────────────────────────────────────────
        if not df_v2b_hub.empty:
            st.markdown("#### V2B por Hub")
            df_v2b_hub_disp = df_v2b_hub.copy()
            df_v2b_hub_disp["v2b_pct"] = df_v2b_hub_disp["v2b_pct"].apply(
                lambda v: f"{v:.1f}%" if pd.notna(v) else ""
            )
            df_v2b_hub_disp.columns = [
                "Hub", "Vis. Totales", "Vis. Convertibles",
                "Vis. No Convertibles", "Res. Totales", "Res. Found", "V2B %"
            ]
            st.dataframe(df_v2b_hub_disp.set_index("Hub"), use_container_width=True)

        st.markdown("---")

        # ── Por Categoría de Visita ──────────────────────────────────────────
        if not df_v2b_cat.empty:
            st.markdown("#### Visitas por Categoría (`nueva_categoria_de_visita`)")
            df_v2b_cat_disp = df_v2b_cat.copy()
            df_v2b_cat_disp.columns = [
                "Categoría", "Vis. Totales", "Vis. Convertibles", "Vis. No Convertibles"
            ]
            st.dataframe(df_v2b_cat_disp.set_index("Categoría"), use_container_width=True)

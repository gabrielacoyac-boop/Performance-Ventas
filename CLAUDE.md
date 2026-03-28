# Reglas de Desarrollo — Ventas MX Dashboard

> Este archivo le dice a Claude Code qué respetar al hacer cambios en esta app.
> **NUNCA modificar las secciones marcadas como ESTABLES sin permiso explícito.**

---

## Reglas generales

1. **Al agregar un nuevo tab**: solo agregar código nuevo. NO tocar los tabs existentes.
2. **Al agregar una nueva query**: seguir exactamente el patrón del `bh` CTE descrito abajo.
3. **Siempre verificar sintaxis** con `python3 -c "import ast; ast.parse(open('app.py').read())"` antes de terminar.
4. **NO usar `replace_all=true`** en edits salvo que sea estrictamente necesario.

---

## Columnas requeridas por CTE `bh` (por función) — ESTABLE, NO MODIFICAR

Cada función tiene su propio `bh` CTE con columnas explícitas.
**Al agregar columnas nuevas: AGREGAR, no reemplazar.**

### `get_summary` (línea ~244)
```
id, email, fecha_reserva, fecha_origen, fecha_handoff, fecha_aprobacion,
fecha_cancelacion_reserva, fecha_venta_declarada, fecha_cancelacion_venta,
fecha_entrega, devolucion_date, b2b, trade_in, metodo_de_pago,
financing_provider, reservation_hub_name, perfil, tipo_de_auto, estimate_flag
```

### `get_share_data` (línea ~540)
```
id, fecha_reserva, fecha_origen, fecha_handoff, fecha_aprobacion,
fecha_cancelacion_reserva, fecha_venta_declarada, fecha_cancelacion_venta,
fecha_entrega, devolucion_date, b2b, trade_in, metodo_de_pago,
financing_provider, reservation_hub_name, perfil, tipo_de_auto, estimate_flag
```

### `get_sla_data` (línea ~678)
```
id, fecha_reserva, fecha_handoff, fecha_aprobacion,
fecha_cancelacion_reserva, fecha_venta_declarada, fecha_entrega,
b2b, trade_in, metodo_de_pago, financing_provider,
reservation_hub_name, perfil, tipo_de_auto, estimate_flag
```

### `get_pipe` (línea ~761)
Lee directo de `serving.bookings_history` (sin CTE bh). No modificar.

### `get_detalle` (línea ~891)
Lee directo de `serving.bookings_history` (sin CTE bh). No modificar.

---

## Reglas críticas de negocio — NUNCA cambiar

| Regla | Correcto | Incorrecto |
|-------|----------|------------|
| Filtro retail | `b2b = 0` | `b2b = false` |
| Filtro B2B | `b2b = 1` | `b2b = true` |
| Columna región | **NO EXISTE** en bookings_history | `region` directa |
| Región derivada | `region_case('reservation_hub_name')` | `region IN (...)` |
| Deduplicación | `ROW_NUMBER() OVER (PARTITION BY id ORDER BY booking_creation_date) = 1` | Sin deduplicar |
| Cache params | Sin prefijo `_` en parámetros de `@st.cache_data` | `_start`, `_conds` |

---

## Columnas que NO existen en `serving.bookings_history`
- `region` → derivar con `region_case('reservation_hub_name')`

---

## Tabs existentes — ESTABLES

```python
tab_pipe, tab_summary, tab_share, tab_sla, tab_detalle, tab_preguntas = st.tabs([
    "📊 Pipe por Etapa", "📋 Summary", "🔀 Share", "⏱️ SLA's", "🔍 Detalle B2C", "💬 Preguntas"
])
```

**Para agregar un tab nuevo:**
1. Agregar la variable al unpack de `st.tabs()`
2. Agregar el nombre al array
3. Crear el bloque `with tab_nuevo:` AL FINAL del archivo
4. NO mover ni reordenar los tabs existentes

---

## Arquitectura de session state — ESTABLE, NO MODIFICAR

### Variables live (sin botón, cambian inmediatamente)
`agrupar_f`, `start_date`, `end_date` se usan **directamente** en las queries.
Cambiar "Agrupar fecha" o "# Períodos" actualiza los datos al instante.

### Variables con botón (requieren "Aplicar filtros")
Solo `conds` (los filtros pesados: b2b, hub, región, banco, etc.) viven en session state.
```python
# CORRECTO — así está implementado
if "af_conds" not in st.session_state:
    st.session_state["af_conds"] = base_conds_sql()

if st.button("🔄 Aplicar filtros"):
    st.session_state["af_conds"] = base_conds_sql()

af = {
    "start":   str(start_date),   # live
    "end":     str(end_date),     # live
    "groupby": agrupar_f,         # live
    "conds":   st.session_state["af_conds"],  # botón
}
```

### ❌ NUNCA hacer esto
```python
# MAL — mete groupby/start/end en session state, rompe el filtro por mes/semana
st.session_state["af"] = {"start": ..., "end": ..., "groupby": agrupar_f, "conds": ...}
```

### Formateo de fechas — SIEMPRE usar af["groupby"]
```python
# CORRECTO
lambda d: fmt_date_col(af["groupby"], d)

# MAL — usa valor live que puede diferir del dato cacheado → columnas duplicadas
lambda d: fmt_date_col(agrupar_f, d)
```

---

## Filtros del sidebar — ESTABLES

Variables disponibles en `build_base_conditions()`:
- `b2b_filter` → "No" / "Yes" / "All"
- `trade_in_filter` → "All" / "Yes" / "No"
- `metodo_pago` → lista de strings
- `bancos` → lista de strings
- `hubs` → lista de strings (reservation_hub_name raw)
- `regiones` → lista de strings (valores derivados)
- `hubs_2` → lista de strings (Hub agrupado, usa HUB_2_MAPPING)
- `perfiles` → lista de strings
- `tipo_autos` → lista de strings

**Para agregar un filtro nuevo**: agregar al sidebar Y a `build_base_conditions()`.
**NO modificar los filtros existentes.**

---

## Constantes globales — ESTABLES

- `KC_PROVIDERS` = `'KUNA OD','KAVAK FINANCIAMIENTO','Kavak Capital'`
- `HUB_2_MAPPING` = dict con 37 hubs (línea ~16)

---

## Patrón para nueva query con bh CTE

```sql
WITH bh AS (
    SELECT id, [columnas necesarias]
    FROM (
        SELECT id, [columnas necesarias], booking_creation_date,
               ROW_NUMBER() OVER (PARTITION BY id ORDER BY booking_creation_date) AS rn
        FROM serving.bookings_history
    ) t WHERE rn = 1
)
SELECT ...
FROM bh
WHERE fecha_reserva::date BETWEEN '{start}' AND '{end}'
{conds}
```

---

## Comandos útiles

```bash
# Verificar sintaxis
python3 -c "import ast; ast.parse(open('app.py').read()); print('OK')"

# Reiniciar app
pkill -f "streamlit run"
cd /home/gabrielacoyac/ventas-dashboard
STREAMLIT_BROWSER_GATHER_USAGE_STATS=false nohup streamlit run app.py --server.headless true > /tmp/streamlit.log 2>&1 &

# Ver errores
tail -30 /tmp/streamlit.log
```

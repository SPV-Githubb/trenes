import streamlit as st
import os
from datetime import datetime, timedelta

# Configuración de la página web
st.set_page_config(page_title="Horarios Trenes Asturias", page_icon="🚉", layout="centered")

st.title("🚉 Buscador de Trenes Asturias")
st.write("Versión Web Inteligente (Renfe + Feve)")

# ==============================================================================
# 1. FUNCIONES AUXILIARES DE CÁLCULO Y FORMATEO
# ==============================================================================

def calcular_duracion_texto(hora_salida, hora_llegada):
    try:
        t_salida = datetime.strptime(hora_salida[:5], "%H:%M")
        t_llegada = datetime.strptime(hora_llegada[:5], "%H:%M")
        if t_llegada < t_salida:
            t_llegada += timedelta(days=1)
        diferencia = t_llegada - t_salida
        total_minutos = int(diferencia.total_seconds() / 60)
        horas = total_minutos // 60
        minutos = total_minutos % 60
        if horas > 0:
            return f"{horas} h {minutos} min"
        return f"{minutos} min"
    except:
        return "--"

def simplificar_dias(dias_juntos):
    if not dias_juntos:
        return ""
    letras_sueltas = dias_juntos.split("-")
    orden_semana = ["L", "M", "X", "J", "V", "S", "D"]
    dias_filtrados = [dia for dia in orden_semana if dia in letras_sueltas]
    if len(dias_filtrados) == 7:
        return "Diario"
    if len(dias_filtrados) == 5 and dias_filtrados[0] == "L" and dias_filtrados[-1] == "V":
        return "L a V"
    return "-".join(dias_filtrados)

# ==============================================================================
# 2. CARGA ULTRA-RÁPIDA DE ESTACIONES (Apuntando a la carpeta datos)
# ==============================================================================

@st.cache_data
def cargar_solo_estaciones():
    estaciones = {}
    # APUNTAMOS A LA CARPETA DATOS
    ruta_stops = os.path.join("datos", "stops.txt")
    
    if not os.path.exists(ruta_stops):
        st.error(f"⚠️ No encuentro 'stops.txt' en la carpeta 'datos'. Buscando en: {os.path.abspath(ruta_stops)}")
        return estaciones

    with open(ruta_stops, "r", encoding="utf-8") as f:
        next(f)
        for linea in f:
            d = linea.strip().split(",")
            if len(d) >= 4:
                codigo = d[0].replace('"', '').strip()
                nombre = d[1].replace('"', '').strip()
                try:
                    lat = float(d[2].replace('"', '').strip())
                    lon = float(d[3].replace('"', '').strip())
                    if 43.0 <= lat <= 43.7 and -7.0 <= lon <= -4.5:
                        #if nombre.lower() == "sama":
                            #nombre = "Sama (Renfe C-1)" if (codigo.startswith("6") or codigo.startswith("7")) else "Sama-Los Llantones (Feve)"
                        #elif nombre.lower() == "la felguera":
                            #nombre = "La Felguera (Renfe C-1)" if (codigo.startswith("6") or codigo.startswith("7")) else "La Felguera (Feve)"
                        if nombre not in estaciones:
                            estaciones[nombre] = codigo
                except:
                    continue
    return estaciones

# Cargamos las estaciones
estaciones = cargar_solo_estaciones()
nombres_estaciones = sorted(list(estaciones.keys()))

# ==============================================================================
# 3. INTERFAZ GRÁFICA WEB
# ==============================================================================

col1, col2 = st.columns(2)
with col1:
    origen = st.selectbox("Estación Origen:", nombres_estaciones, index=None, placeholder="Elige origen...")
with col2:
    destino = st.selectbox("Estación Destino:", nombres_estaciones, index=None, placeholder="Elige destino...")

if st.button("🔍 Buscar Horarios", use_container_width=True):
    if not origen or not destino:
        st.error("Por favor, selecciona origen y destino.")
    else:
        cod_origen = estaciones[origen]
        cod_destino = estaciones[destino]
        
        with st.spinner("Procesando horarios de Renfe y Feve..."):
            
            # Rutas corregidas apuntando a la carpeta datos
            ruta_calendar = os.path.join("datos", "calendar.txt")
            ruta_trips = os.path.join("datos", "trips.txt")
            ruta_stop_times = os.path.join("datos", "stop_times.txt")
            ruta_stops = os.path.join("datos", "stops.txt")

            # A. Cargar calendario
            calendario_dias = {}
            if os.path.exists(ruta_calendar):
                with open(ruta_calendar, "r", encoding="utf-8") as f:
                    next(f)
                    for linea in f:
                        d = linea.strip().split(",")
                        if len(d) >= 8:
                            s_id = d[0].replace('"', '').strip()
                            dias = []
                            if d[1].strip() == "1": dias.append("L")
                            if d[2].strip() == "1": dias.append("M")
                            if d[3].strip() == "1": dias.append("X")
                            if d[4].strip() == "1": dias.append("J")
                            if d[5].strip() == "1": dias.append("V")
                            if d[6].strip() == "1": dias.append("S")
                            if d[7].strip() == "1": dias.append("D")
                            calendario_dias[s_id] = "-".join(dias)

            # B. Cargar trips
            dias_por_trip = {}
            if os.path.exists(ruta_trips):
                with open(ruta_trips, "r", encoding="utf-8") as f:
                    next(f)
                    for linea in f:
                        d = linea.strip().split(",")
                        if len(d) >= 3:
                            s_id = d[1].replace('"', '').strip()
                            t_id = d[2].replace('"', '').strip()
                            if s_id in calendario_dias:
                                dias_por_trip[t_id] = calendario_dias[s_id]

            # C. Función para buscar tramos directos
            def obtener_directos(c_orig, c_dest):
                res = []
                if not os.path.exists(ruta_stop_times): return res
                pas_origen, pas_destino = {}, {}
                with open(ruta_stop_times, "r", encoding="utf-8") as f:
                    next(f)
                    for linea in f:
                        d = linea.strip().split(",")
                        if len(d) < 5: continue
                        t_id = d[0].replace('"', '').strip()
                        h_lleg = d[1].replace('"', '').strip()
                        s_id = d[3].replace('"', '').strip()
                        try: sec = int(d[4].replace('"', '').strip())
                        except: continue
                        if s_id == c_orig: pas_origen.setdefault(t_id, []).append((h_lleg, sec))
                        if s_id == c_dest: pas_destino.setdefault(t_id, []).append((h_lleg, sec))
                
                for t_id, origenes in pas_origen.items():
                    if t_id in pas_destino:
                        for h_orig, s_orig in origenes:
                            for h_dest, s_dest in pas_destino[t_id]:
                                hora_s = f"00:{h_orig[3:]}" if h_orig.startswith("24:") else (f"01:{h_orig[3:]}" if h_orig.startswith("25:") else h_orig[:5])
                                hora_l = f"00:{h_dest[3:]}" if h_dest.startswith("24:") else (f"01:{h_dest[3:]}" if h_dest.startswith("25:") else h_dest[:5])
                                try:
                                    ts_s = datetime.strptime(hora_s, "%H:%M")
                                    ts_l = datetime.strptime(hora_l, "%H:%M")
                                except: continue
                                if s_orig < s_dest or ts_s < ts_l:
                                    res.append({
                                        "Salida": hora_s, "Llegada": hora_l,
                                        "Duración": calcular_duracion_texto(hora_s, hora_l),
                                        "Línea": "Renfe/Feve", "Días": dias_por_trip.get(t_id, "Diario"),
                                        "Nota": "Directo"
                                    })
                return res

            # Ejecutar búsqueda directa
            trenes_encontrados = obtener_directos(cod_origen, cod_destino)
            
            # D. Transbordo triple si no hay directo
            if len(trenes_encontrados) == 0:
                ciudades_puente = ["berrón", "berron", "oviedo", "corredoria"]
                codigos_puente = []
                nombre_del_codigo = {}
                if os.path.exists(ruta_stops):
                    with open(ruta_stops, "r", encoding="utf-8") as f:
                        next(f)
                        for linea in f:
                            d = linea.strip().split(",")
                            if len(d) >= 2:
                                c_s = d[0].replace('"', '').strip()
                                n_s = d[1].replace('"', '').strip()
                                for puente in ciudades_puente:
                                    if puente in n_s.lower():
                                        if c_s not in codigos_puente:
                                            codigos_puente.append(c_s)
                                            if "berron" in n_s.lower() or "berrón" in n_s.lower(): nombre_del_codigo[c_s] = "El Berrón"
                                            elif "corredoria" in n_s.lower(): nombre_del_codigo[c_s] = "La Corredoria"
                                            elif "oviedo" in n_s.lower(): nombre_del_codigo[c_s] = "Oviedo"
                                            else: nombre_del_codigo[c_s] = n_s

                for cod_puente in codigos_puente:
                    tramo1 = obtener_directos(cod_origen, cod_puente)
                    tramo2 = obtener_directos(cod_puente, cod_destino)
                    for t1 in tramo1:
                        for t2 in tramo2:
                            try:
                                h_llegada_p = datetime.strptime(t1["Llegada"], "%H:%M")
                                h_salida_p = datetime.strptime(t2["Salida"], "%H:%M")
                            except: continue
                            minutos_espera = int((h_salida_p - h_llegada_p).total_seconds() / 60)
                            if 2 <= minutos_espera <= 120:
                                nombre_puente = nombre_del_codigo[cod_puente]
                                trenes_encontrados.append({
                                    "Salida": t1["Salida"], "Llegada": t2["Llegada"],
                                    "Duración": calcular_duracion_texto(t1["Salida"], t2["Llegada"]),
                                    "Línea": "Enlace Combinado", "Días": t1["Días"],
                                    "Nota": f"Transbordo en {nombre_puente} (Espera: {minutos_espera} min)"
                                })

            # E. Agrupar y mostrar resultados
            if len(trenes_encontrados) > 0:
                agrupados = {}
                for t in trenes_encontrados:
                    clave = (t["Salida"], t["Llegada"], t["Nota"], t["Duración"], t["Línea"])
                    agrupados.setdefault(clave, []).append(t["Días"])
                
                lista_final = []
                for clave, lista_dias in agrupados.items():
                    lista_final.append({
                        "Salida": clave[0], "Llegada": clave[1], "Duración": clave[3],
                        "Línea": clave[4], "Días": simplificar_dias("-".join(lista_dias)), "Nota": clave[2]
                    })
                lista_final = sorted(lista_final, key=lambda x: x["Salida"])
                st.success(f"Se han encontrado {len(lista_final)} combinaciones:")
                st.dataframe(lista_final, use_container_width=True, hide_index=True)
            else:
                st.warning("No se encontraron trenes ni combinaciones posibles.")
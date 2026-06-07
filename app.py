import streamlit as st
import os
from datetime import datetime, timedelta


# ==============================================================================
# SISTEMA DE AUTO-LIMPIEZA Y DETECCIÓN DE NUEVOS DATOS
# ==============================================================================
def verificar_y_limpiar_datos():
    carpeta_in = "datosIn"
    carpeta_out = "datos"
    
    # Si ni siquiera existe datosIn, no hacemos nada
    if not os.path.exists(carpeta_in):
        os.makedirs(carpeta_in, exist_ok=True)
        return

    # Comprobamos si hay archivos clave en datosIn
    archivo_control_in = os.path.join(carpeta_in, "stop_times.txt")
    archivo_control_out = os.path.join(carpeta_out, "stop_times.txt")
    
    if not os.path.exists(archivo_control_in):
        return # Si no hay datos nuevos para procesar, salimos
        
    necesita_limpieza = False
    
    # Si la carpeta 'datos' está vacía o el archivo de origen es más nuevo que el limpio, toca limpiar
    if not os.path.exists(archivo_control_out):
        necesita_limpieza = True
    else:
        fecha_in = os.path.getmtime(archivo_control_in)
        fecha_out = os.path.getmtime(archivo_control_out)
        if fecha_in > fecha_out: # El archivo original es más reciente
            necesita_limpieza = True

    if necesita_limpieza:
        # Mostramos un mensaje temporal en la web mientras procesa el archivo gigante
        with st.spinner("🔄 ¡Detectados nuevos horarios en 'datosIn'! Optimizando base de datos para Asturias..."):
            os.makedirs(carpeta_out, exist_ok=True)
            
            # 1. Limpiar stops.txt
            codigos_asturias = set()
            if os.path.exists(os.path.join(carpeta_in, "stops.txt")):
                with open(os.path.join(carpeta_in, "stops.txt"), "r", encoding="utf-8") as f_in, \
                     open(os.path.join(carpeta_out, "stops.txt"), "w", encoding="utf-8") as f_out:
                    f_out.write(f_in.readline()) # Cabecera
                    for linea in f_in:
                        d = linea.strip().split(",")
                        if len(d) >= 4:
                            codigo = d[0].replace('"', '').strip()
                            try:
                                lat = float(d[2].replace('"', '').strip())
                                lon = float(d[3].replace('"', '').strip())
                                if 43.0 <= lat <= 43.7 and -7.2 <= lon <= -4.5:
                                    codigos_asturias.add(codigo)
                                    f_out.write(linea)
                            except: continue

            # 2. Limpiar stop_times.txt
            trips_asturias = set()
            if os.path.exists(os.path.join(carpeta_in, "stop_times.txt")):
                with open(os.path.join(carpeta_in, "stop_times.txt"), "r", encoding="utf-8") as f_in, \
                     open(os.path.join(carpeta_out, "stop_times.txt"), "w", encoding="utf-8") as f_out:
                    f_out.write(f_in.readline()) # Cabecera
                    for linea in f_in:
                        d = linea.strip().split(",")
                        if len(d) < 5: continue
                        t_id = d[0].replace('"', '').strip()
                        s_id = d[3].replace('"', '').strip()
                        if s_id in codigos_asturias:
                            trips_asturias.add(t_id)
                            f_out.write(linea)

            # 3. Limpiar trips.txt y calendar.txt
            services_asturias = set()
            if os.path.exists(os.path.join(carpeta_in, "trips.txt")):
                with open(os.path.join(carpeta_in, "trips.txt"), "r", encoding="utf-8") as f_in, \
                     open(os.path.join(carpeta_out, "trips.txt"), "w", encoding="utf-8") as f_out:
                    f_out.write(f_in.readline())
                    for linea in f_in:
                        d = linea.strip().split(",")
                        if len(d) >= 3:
                            s_id = d[1].replace('"', '').strip()
                            t_id = d[2].replace('"', '').strip()
                            if t_id in trips_asturias:
                                services_asturias.add(s_id)
                                f_out.write(linea)

            if os.path.exists(os.path.join(carpeta_in, "calendar.txt")):
                with open(os.path.join(carpeta_in, "calendar.txt"), "r", encoding="utf-8") as f_in, \
                     open(os.path.join(carpeta_out, "calendar.txt"), "w", encoding="utf-8") as f_out:
                    f_out.write(f_in.readline())
                    for linea in f_in:
                        d = linea.strip().split(",")
                        if len(d) >= 1:
                            s_id = d[0].replace('"', '').strip()
                            if s_id in services_asturias:
                                f_out.write(linea)
            
            # Limpiamos el caché antiguo de Streamlit para que cargue los nuevos archivos inmediatamente
            st.cache_data.clear()
        st.toast("🎉 ¡Datos de Asturias actualizados con éxito!", icon="🚀")


# Configuración de la página web
st.set_page_config(page_title="Horarios Trenes Asturias", page_icon="🚉", layout="centered")

st.title("🚉 Buscador de Trenes Asturias")
st.write("Salvador")

# ==============================================================================
# PANEL DE CONTROL: MODIFICA ESTA LISTA PARA AÑADIR O QUITAR BOTONES FIJOS
# ==============================================================================
ESTACIONES_FAVORITAS = ["Nava", "Pola de Siero", "Oviedo", "Parque Principado"]

# ==============================================================================
# MEMORIA DE ESTADO (Inicialización de las variables de pantalla)
# ==============================================================================
if "pantalla" not in st.session_state:
    st.session_state.pantalla = 1

if "origen_elegido" not in st.session_state:
    st.session_state.origen_elegido = None

if "destino_elegido" not in st.session_state:
    st.session_state.destino_elegido = None

# ==============================================================================
# FUNCIONES AUXILIARES (Cálculos, formatos y carga de estaciones)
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
# CARGA INTELIGENTE Y ÚNICA EN MEMORIA RAM (VELOCIDAD RAYO)
# ==============================================================================
@st.cache_data
def cargar_todo_el_sistema_gtfs():
    estaciones = {}
    itinerarios = {}
    
    ruta_stops = os.path.join("datos", "stops.txt")
    ruta_stop_times = os.path.join("datos", "stop_times.txt")
    
    if not os.path.exists(ruta_stops) or not os.path.exists(ruta_stop_times):
        return estaciones, itinerarios

    # 1. Leer las estaciones una sola vez
    with open(ruta_stops, "r", encoding="utf-8") as f:
        next(f)
        for linea in f:
            d = linea.strip().split(",")
            if len(d) >= 2:
                codigo = d[0].replace('"', '').strip()
                nombre = d[1].replace('"', '').strip()
                
                if nombre not in estaciones:
                    estaciones[nombre] = codigo

    # 2. Indexar stop_times en memoria usando los códigos ya filtrados
    # Esto evita procesar líneas basura de otras provincias de España
    codigos_validos = set(estaciones.values())
    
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
            
            if s_id in codigos_validos:
                # Buscamos el nombre de la estación al revés
                nombre_est = [k for k, v in estaciones.items() if v == s_id][0]
                itinerarios.setdefault(t_id, []).append((sec, h_lleg[:5], nombre_est))
                
    # Ordenar secuencias
    for t_id in itinerarios:
        itinerarios[t_id] = sorted(itinerarios[t_id], key=lambda x: x[0])

    return estaciones, itinerarios

# 1. Comprobamos de forma invisible si el usuario ha metido algo nuevo en datosIn
verificar_y_limpiar_datos()

# Ejecutamos la súper carga una sola vez al arrancar la app de verdad
estaciones, itinerarios_globales = cargar_todo_el_sistema_gtfs()
nombres_estaciones = sorted(list(estaciones.keys()))

# ==============================================================================
# PANTALLA 1: SELECCIÓN DE ORIGEN
# ==============================================================================
if st.session_state.pantalla == 1:
    st.subheader("Paso 1: ¿De dónde sales?")
    
    st.write("📍 Accesos rápidos:")
    columnas_fav = st.columns(len(ESTACIONES_FAVORITAS))
    for i, est_fav in enumerate(ESTACIONES_FAVORITAS):
        with columnas_fav[i]:
            if st.button(est_fav, key=f"orig_fav_{i}", use_container_width=True):
                st.session_state.origen_elegido = est_fav
                st.session_state.pantalla = 2
                st.rerun()
                
    st.write("--- o búscala en el listado ---")
    
    origen = st.selectbox("Selecciona otra estación de origen:", nombres_estaciones, index=None, placeholder="Busca o selecciona origen...")
    
    if st.button("Siguiente ➡️", use_container_width=True):
        if not origen:
            st.error("Por favor, selecciona una estación para continuar.")
        else:
            st.session_state.origen_elegido = origen
            st.session_state.pantalla = 2
            st.rerun()

# ==============================================================================
# PANTALLA 2: SELECCIÓN DE DESTINO
# ==============================================================================
elif st.session_state.pantalla == 2:
    st.subheader("Paso 2: ¿A dónde vas?")
    st.info(f"📍 **Origen seleccionado:** {st.session_state.origen_elegido}")
    
    st.write("🏁 Accesos rápidos:")
    columnas_fav = st.columns(len(ESTACIONES_FAVORITAS))
    
    for i, est_fav in enumerate(ESTACIONES_FAVORITAS):
        with columnas_fav[i]:
            es_mismo_que_origen = (est_fav == st.session_state.origen_elegido)
            
            es_destino_seleccionado = (est_fav == st.session_state.destino_elegido)
            tipo_boton = "primary" if es_destino_seleccionado else "secondary"
            
            if st.button(est_fav, key=f"dest_fav_{i}", disabled=es_mismo_que_origen, type=tipo_boton, use_container_width=True):
                st.session_state.destino_elegido = est_fav
                st.rerun()

    st.write("--- o búscala en el listado ---")
    
    indice_defecto = None
    if st.session_state.destino_elegido in nombres_estaciones:
        indice_defecto = nombres_estaciones.index(st.session_state.destino_elegido)
    
    destino_final = st.selectbox(
        "Selecciona otra estación de destino:", 
        nombres_estaciones, 
        index=indice_defecto, 
        placeholder="Busca o selecciona destino..."
    )
    
    # Guardamos el estado del desplegable en nuestra memoria por si acaso cambia a mano
    if destino_final:
        st.session_state.destino_elegido = destino_final
    
    col_buscar, col_volver = st.columns([3, 1])
    with col_volver:
        if st.button("⬅️ Atrás", use_container_width=True):
            st.session_state.pantalla = 1
            st.session_state.origen_elegido = None
            st.session_state.destino_elegido = None
            st.rerun()

    with col_buscar:
        if st.button("🔍 Buscar Horarios", type="primary", use_container_width=True):
            if not st.session_state.destino_elegido:
                st.error("Por favor, selecciona una estación de destino.")
            elif st.session_state.destino_elegido == st.session_state.origen_elegido:
                st.error("El destino no puede ser igual al origen.")
            else:
                # Si todo está correcto, saltamos a la pantalla 3 de resultados
                st.session_state.pantalla = 3
                st.rerun()

# ==============================================================================
# PANTALLA 3: MOSTRAR RESULTADOS COMPLETOS Y LIMPIOS
# ==============================================================================
elif st.session_state.pantalla == 3:
    st.subheader("Horarios Disponibles")
    
    # Un cartel elegante resumiendo el viaje actual
    st.success(f"💚 **Viaje:** {st.session_state.origen_elegido} ➡️ {st.session_state.destino_elegido}")
    
    # Ejecutamos el motor de búsqueda dentro de un cargador visual
    with st.spinner("Buscando las mejores combinaciones..."):
        cod_origen = estaciones[st.session_state.origen_elegido]
        cod_destino = estaciones[st.session_state.destino_elegido]
        
        ruta_calendar = os.path.join("datos", "calendar.txt")
        ruta_trips = os.path.join("datos", "trips.txt")
        ruta_stop_times = os.path.join("datos", "stop_times.txt")
        ruta_stops = os.path.join("datos", "stops.txt")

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

        trenes_encontrados = obtener_directos(cod_origen, cod_destino)
        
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
                        #Tiempo de espera entre combinaciones.
                        if 2 <= minutos_espera <= 40:
                            nombre_puente = nombre_del_codigo[cod_puente]
                            trenes_encontrados.append({
                                "Salida": t1["Salida"], "Llegada": t2["Llegada"],
                                "Duración": calcular_duracion_texto(t1["Salida"], t2["Llegada"]),
                                "Línea": "Enlace Combinado", "Días": t1["Días"],
                                "Nota": f"Transbordo en {nombre_puente} (Espera: {minutos_espera} min)"
                            })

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
  
            # === ======================================= ===
            for tren in lista_final:
                # 1. Comprobamos si es un transbordo para preparar un texto descriptivo
                info_ruta = ""
                if "Transbordo" in tren['Nota']:
                    # Extraemos el lugar y el tiempo (ej: "Transbordo en El Berrón (Espera: 15 min)")
                    info_ruta = f"   |   ⚠️ {tren['Nota']}"

                # 2. Creamos el título de la tarjeta incluyendo si es directo o transbordo
                titulo_tarjeta = f"🕒 {tren['Salida']} ➡️ {tren['Llegada']}   |   ⏱️ {tren['Duración']}   |   📅 {tren['Días']}{info_ruta}"
                
                with st.expander(titulo_tarjeta):
                    st.write("📌 **Itinerario detallado del viaje:**")
                    
                    # 1. CASO A: ES UN VIAJE CON TRANSBORDO (Dos trenes)
                    if "Transbordo" in tren['Nota']:
                        # Necesitamos identificar los dos trenes. 
                        # El primero sale de nuestro origen a la hora de 'Salida'
                        trip_1 = None
                        for t_id, paradas in itinerarios_globales.items():
                            if paradas and any(p[1] == tren['Salida'] and p[2] == st.session_state.origen_elegido for p in paradas):
                                trip_1 = t_id
                                break
                        
                        # El segundo llega a nuestro destino final a la hora de 'Llegada'
                        trip_2 = None
                        for t_id, paradas in itinerarios_globales.items():
                            if paradas and any(p[1] == tren['Llegada'] and p[2] == st.session_state.destino_elegido for p in paradas):
                                trip_2 = t_id
                                break
                        
                        # Dibujamos el tramo 1
                        if trip_1 and trip_1 in itinerarios_globales:
                            st.write("🚂 **Primer Tren:**")
                            en_ruta = False
                            for sec, hora, nombre in itinerarios_globales[trip_1]:
                                if nombre == st.session_state.origen_elegido:
                                    en_ruta = True
                                    st.markdown(f"🟢 **{nombre}** — `{hora}` *(Salida)*")
                                    continue
                                if en_ruta:
                                    # Paramos en cualquier estación que huela a la ciudad de transbordo
                                    if "berrón" in nombre.lower() or "berron" in nombre.lower() or "oviedo" in nombre.lower() or "corredoria" in nombre.lower():
                                        st.markdown(f"🟠 **{nombre}** — `{hora}` *(Llegada para transbordo)*")
                                        break
                                    else:
                                        st.markdown(f"▪️ {nombre} — `{hora}`")
                        
                        # Dibujamos el nexo de unión (La espera)
                        st.warning(f"🔌 {tren['Nota']}")
                        
                        # Dibujamos el tramo 2
                        if trip_2 and trip_2 in itinerarios_globales:
                            st.write("🚂 **Segundo Tren:**")
                            en_ruta = False
                            # Para el segundo tren, buscamos cuándo sale de la estación puente
                            for sec, hora, nombre in itinerarios_globales[trip_2]:
                                if "berrón" in nombre.lower() or "berron" in nombre.lower() or "oviedo" in nombre.lower() or "corredoria" in nombre.lower():
                                    en_ruta = True
                                    st.markdown(f"🟠 **{nombre}** — `{hora}` *(Salida del transbordo)*")
                                    continue
                                if en_ruta:
                                    if nombre == st.session_state.destino_elegido:
                                        st.markdown(f"🔴 **{nombre}** — `{hora}` *(Llegada Final)*")
                                        break
                                    else:
                                        st.markdown(f"▪️ {nombre} — `{hora}`")

                    # 2. CASO B: VIAJE SIN TRANSBORDO (El de siempre, va directo)
                    else:
                        trip_valido = None
                        for t_id, paradas in itinerarios_globales.items():
                            if paradas and any(p[1] == tren['Salida'] and p[2] == st.session_state.origen_elegido for p in paradas):
                                trip_valido = t_id
                                break
                        
                        if trip_valido and trip_valido in itinerarios_globales:
                            en_ruta = False
                            for sec, hora, nombre in itinerarios_globales[trip_valido]:
                                if nombre == st.session_state.origen_elegido:
                                    en_ruta = True
                                    st.markdown(f"🟢 **{nombre}** — `{hora}` *(Salida)*")
                                    continue
                                
                                if en_ruta:
                                    if nombre == st.session_state.destino_elegido:
                                        st.markdown(f"🔴 **{nombre}** — `{hora}` *(Llegada)*")
                                        en_ruta = False
                                        break
                                    else:
                                        st.markdown(f"▪️ {nombre} — `{hora}`")
                        else:
                            # Respaldo simple por si acaso
                            st.markdown(f"🟢 **{st.session_state.origen_elegido}** — `{tren['Salida']}`")
                            st.markdown(f"🔴 **{st.session_state.destino_elegido}** — `{tren['Llegada']}`")
            # =======================================================
        else:
            st.warning("No se encontraron trenes ni combinaciones posibles para esta ruta.")
            
    st.write("---")
    
    # BOTÓN GIGANTE PARA VOLVER AL PRINCIPIO
    if st.button("🔄 Nueva Búsqueda (Volver al Inicio)", type="primary", use_container_width=True):
        # Limpiamos por completo la memoria de la sesión para evitar bucles
        st.session_state.clear()
        # Forzamos el reinicio limpio
        st.rerun()
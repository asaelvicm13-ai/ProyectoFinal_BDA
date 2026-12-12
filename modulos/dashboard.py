import streamlit as st
import pandas as pd
import plotly.express as px
from db_mongo import conectar_mongo
from db_postgres import conectar_postgres

def mostrar_modulo_dasboard(user, password):
    st.title("Dashborad y reportes")
    try:
        conn = conectar_postgres(user, password)
        df_activos = pd.read_sql_query("select count(*) as Total from socio where estatus_membresia = 'Activo';", conn)
        df_ingresos = pd.read_sql_query("select coalesce(sum(monto), 0) as Total  from pago;", conn)
        df_asis = pd.read_sql_query("select count(*) as Total from asistencia where resultado_validacion = 'Permitido';",conn)
        conn.close()

        client_mg, db_mg = conectar_mongo(user, password)
        total_rutinas = db_mg["rutinas"].count_documents({"estatus":"Activa"})
        client_mg.close()

        k1,k2,k3,k4 = st.columns(4)
        k1.metric("Socios Activos", int(df_activos["total"][0]))
        k2.metric("Ingresos Totales", f"${float(df_ingresos["total"][0]):,.2f}")
        k3.metric("Accesos Permitidos", int(df_asis["total"][0]))
        k4.metric("Rutinas Activas", total_rutinas)
    except Exception as e:
        st.error(f"Error al cargar KPIs: {e}")  
    st.divider()
    tab_pg, tab_mg = st.tabs(["Reportes Financieros (Obtenidos de PostreSQL)", "Reportes sobre Rutinas (Obtenidos de MongoDB)"])

    with tab_pg:
        try:
            conn = conectar_postgres(user, password)
            st.subheader("Ingresos Mensuales y Acumulado Anual")
            query_ingresos = """
                with ingresos_por_mes as (
                    select
                        date_trunc('month', fecha_hora)::date as mes,
                        count(*) as total_pagos,
                        sum(monto) as ingreso_mensual
                    from pago
                    group by date_trunc('month', fecha_hora)
                )
                select
                    to_char(mes, 'YYYY-MM') as periodo,
                    total_pagos,
                    ingreso_mensual,
                    sum(ingreso_mensual) OVER (
                        partition by extract(year from mes)
                        order by mes
                    ) as ingreso_acumulado_anual
                from ingresos_por_mes
                order by mes;
            """
            df_mes = pd.read_sql_query(query_ingresos, conn)
            if not df_mes.empty:
                fig_mes = px.bar(
                    df_mes,
                    x="periodo",
                    y=["ingreso_mensual", "ingreso_acumulado_anual"],
                    barmode="group",  # barras juntas
                    title="Ingreso Mensual vs Acumulado Anual"
                )
                st.plotly_chart(fig_mes, use_container_width=True)  # dibuja gráfica
                st.dataframe(df_mes, use_container_width=True, hide_index=True)
            else:
                st.info("Aún no hay pagos registrados.")

            st.subheader("Ingresos por Plan y Metodo de Pago")
            query_plan = """
                select
                    pm.nombre_plan,
                    p.metodo_pago,
                    count(p.folio) as cantidad_pagos,
                    sum(p.monto) as total_ingresos,
                    round(100*sum(p.monto)/sum(sum(p.monto)) over(),2) as porcentaje_total
                    from pago p
                    join plan_membresia pm on p.fk_plan = pm.id_plan
                    group by pm.nombre_plan, p.metodo_pago
                    order by total_ingresos desc;
            """
            df_planes = pd.read_sql_query(query_plan, conn)
            if not df_planes.empty:
                fig_plan = px.bar(
                    df_planes,
                    x="nombre_plan",
                    y="total_ingresos",
                    color = "metodo_pago",
                    title="Ingresos por Plan y Metodo de pago"
                )
                st.plotly_chart(fig_plan, use_container_width=True)
                st.dataframe(df_planes, use_container_width=True, hide_index=True)
            else:
                st.info("Sin datos de pagos por plan")

            st.divider()
            st.subheader("Socios Con mas Asistencias por Plan")
            #Tablas; persona, socio, asistencia, plan
            query_rank="""
                WITH conteo_asistencias AS (
                    SELECT
                        s.id_socio,
                        concat_ws(' ', (per.nombre_com).nombre, (per.nombre_com).ap_paterno) as nombre_socio,
                        pm.nombre_plan,
                        COUNT(a.id_asistencia) AS total_asistencias
                    FROM socio s
                    INNER JOIN persona per ON s.id_socio = per.id_persona
                    INNER JOIN plan_membresia pm ON s.fk_plan = pm.id_plan
                    LEFT JOIN asistencia a
                        ON s.id_socio = a.fk_socio
                       AND a.resultado_validacion = 'Permitido'
                    GROUP BY s.id_socio, (per.nombre_com).nombre, (per.nombre_com).ap_paterno, pm.nombre_plan
                )
                SELECT
                    nombre_plan AS "Plan",
                    RANK() OVER (
                        PARTITION BY nombre_plan
                        ORDER BY total_asistencias DESC
                    ) AS "Posición",
                    id_socio AS "ID",
                    nombre_socio AS "Socio",
                    total_asistencias AS "Asistencias"
                FROM conteo_asistencias
                ORDER BY nombre_plan, "Posición";
            """
            df_rank = pd.read_sql_query(query_rank, conn)
            st.dataframe(df_rank, use_container_width=True, hide_index=True)

            st.divider()
            st.subheader("Alerta: Socios Vencidos o Proximos a Vencer")
            query_alerta = """
                select
                    s.id_socio as "ID",
                    concat_ws(' ', (per.nombre_com).nombre, (per.nombre_com).ap_paterno) as nombre_socio,
                    per.telefono as "Telefono",
                    coalesce(pm.nombre_plan, 'Sin plan') as "Plan",
                    s.estatus_membresia as "Estatus",
                    s.fecha_vencimiento_plan as "Vencimiento",
                    (s.fecha_vencimiento_plan - current_date) as "Dias Restantes"
                    from socio s
                    join persona per on s.id_socio = per.id_persona
                    left join plan_membresia pm on s.fk_plan = pm.id_plan
                    where s.estatus_membresia = 'Vencido' or  (s.estatus_membresia='Activo' and s.fecha_vencimiento_plan <= current_date + interval '7 days')
                    order by s.fecha_vencimiento_plan asc
            """
            df_alerta = pd.read_sql_query(query_alerta, conn)
            st.dataframe(df_alerta, use_container_width=True, hide_index=True)
            conn.close()

        except Exception as e:
            st.error(f"Hubo un error en los reportes: {e}")

    with tab_mg:
        try:
            client_mg, db_mg = conectar_mongo(user,password)
            col1, col2 = st.columns(2)
            with col1:
                st.subheader("Rutinas Por Objetivo")
                pipe_obj = [
                    {"$group": {"_id":"$objetivo_principal", "total":{"$sum":1}}}, #para agrupar y contar
                    {"$sort": {"total":-1}} 
                ]
                res_obj = list(db_mg["rutinas"].aggregate(pipe_obj))
                if res_obj:
                    df_obj = pd.DataFrame(res_obj)
                    df_obj.columns =["Objetivo", "Total Rutinas"]
                    fig_obj = px.pie(df_obj, names="Objetivo", values="Total Rutinas", title="Distribucion de Objetivos")
                    st.plotly_chart(fig_obj, use_container_width=True)
            with col2:
                st.subheader("Top Ejercicios")
                pipe_ej = [
                    {"$match":{"estatus":"Activa"}},
                    {"$unwind":"$dias_entrenamiento"},
                    {"$unwind":"$dias_entrenamiento.ejercicios"},
                    {"$project":{
                        "ejercicio": {
                            "$ifNull":[
                                "$dias_entrenamiento.ejercicios.nombre_ejercicio", 
                                {"$ifNull": [
                                    "$dias_entrenamiento.ejercicios.nombre_actividad",
                                    {"$ifNull":[
                                        "$dias_entrenamiento.ejercicios.nombre_movimiento",
                                        "Desconocido"
                                    ]}
                                ]}
                            ]
                        }
                    }},
                    {"$group": {"_id":"$ejercicio", "veces":{"$sum":1}}},
                    {"$sort":{"veces":-1}},
                    {"$limit":10}
                ]
                res_ej = list(db_mg["rutinas"].aggregate(pipe_ej))

                if res_ej:
                    df_ej = pd.DataFrame(res_ej)
                    df_ej.columns =["Ejercicio","Asignaciones"]
                    fig_ej = px.bar(df_ej, x="Ejercicio", y ="Asignaciones", title="Top Ejercicios")
                    st.plotly_chart(fig_ej, use_container_width=True)
                else:
                    st.info("No hay ejercicios en rutinas activas")
            st.divider()
            st.subheader("Evolucion de Peso Corporal Por Socio")

            conn = conectar_postgres(user, password)
            df_soc = pd.read_sql_query(
                """
                SELECT id_socio, texto_opcion 
                FROM perfil_socio 
                ORDER BY id_socio;
                """, conn)
            conn.close()

            if not df_soc.empty:
                dict_socio = dict(zip(df_soc["texto_opcion"], df_soc["id_socio"].astype(int)))
                socio_text =st.selectbox("Selecciona un socio para ver su progreso", list(dict_socio.keys()))
                id_sel=dict_socio[socio_text]
                evals = list(db_mg["evaluacion_fisica"].find({"id_socio": id_sel}, {"fecha_evaluacion": 1, "peso_corporal_kg": 1, "_id": 0}).sort("fecha_evaluacion", 1))
                if evals:
                    df_evo = pd.DataFrame(evals)
                    fig_evo = px.line(
                        df_evo,
                        x="fecha_evaluacion",
                        y="peso_corporal_kg",
                        markers=True,
                        title=f"Historial de Peso — {socio_text}"
                    )
                    st.plotly_chart(fig_evo, use_container_width=True)
                    st.dataframe(df_evo, use_container_width=True, hide_index=True)
                else:
                    st.info("Este socio aun no tiene evaluaciones fisicas registradas")
            client_mg.close()

        except Exception as e:
            st.error(f"Hubo un error al obtener los reportes: {e}")


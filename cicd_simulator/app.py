"""
Módulo principal de la interfaz Streamlit para el simulador CI/CD.
Renderiza el dashboard completo con todas las secciones del simulador.
"""

import time
import streamlit as st
from datetime import datetime
from typing import Optional

from pipeline_engine import CICDSimulator
from config import (
    APP_TITLE, APP_ICON,
    AGENT_OS_ICONS, AGENT_STATUS_ICONS,
    STATUS_IDLE, STATUS_BUSY,
    STATUS_ICONS, LOG_LEVEL_COLORS,
    LOG_INFO, LOG_WARNING, LOG_ERROR, LOG_SUCCESS,
    STAGE_PENDING, STAGE_RUNNING, STAGE_SUCCESS, STAGE_FAILED,
    AGENT_OS_LIST,
)
from exceptions import StackEmptyError, QueueEmptyError

# ---------------------------------------------------------------------------
# Paleta de colores pastel
# ---------------------------------------------------------------------------
PASTEL = {
    "bg":           "#f5f0ff",   # lavanda muy suave
    "card":         "#ffffff",
    "card_border":  "#e0d7f5",
    "accent":       "#c9b8f0",   # lavanda media
    "blue":         "#b8d8f0",   # azul pastel
    "green":        "#b8f0d0",   # verde pastel
    "red":          "#f0b8c0",   # rojo pastel
    "yellow":       "#f0e6b8",   # amarillo pastel
    "pink":         "#f0b8e0",   # rosa pastel
    "text":         "#4a4060",   # texto oscuro suave
    "subtext":      "#8a7aaa",   # texto secundario
    "divider":      "#e8e0f5",
    "header_bg":    "#ede5ff",
    "console_bg":   "#f8f5ff",
    "console_border":"#d5c8f0",
    "idle_border":  "#b8f0d0",
    "busy_border":  "#f0b8c0",
    "stage_pending":"#e8e0f5",
    "stage_running":"#f0e6b8",
    "stage_success":"#b8f0d0",
    "stage_failed": "#f0b8c0",
    "deploy_current":"#d0f0e0",
    "deploy_old":   "#f5f0ff",
    "log_info":     "#7ab8e0",
    "log_warn":     "#e0c870",
    "log_error":    "#e07880",
    "log_success":  "#70c890",
}

GLOBAL_CSS = f"""
<style>
    /* Fondo general */
    .stApp {{
        background-color: {PASTEL['bg']};
        color: {PASTEL['text']};
        font-family: 'Segoe UI', sans-serif;
    }}

    /* Encabezados de sección */
    h2, h3 {{
        color: {PASTEL['text']} !important;
    }}

    /* Inputs */
    .stTextInput > div > input,
    .stSelectbox > div > div {{
        background: {PASTEL['card']} !important;
        color: {PASTEL['text']} !important;
        border-color: {PASTEL['card_border']} !important;
        border-radius: 8px !important;
    }}

    /* Formularios */
    div[data-testid="stForm"] {{
        background: {PASTEL['card']};
        border: 1.5px solid {PASTEL['card_border']};
        border-radius: 14px;
        padding: 16px;
    }}

    /* Botones primarios */
    .stButton > button[kind="primary"] {{
        background: linear-gradient(135deg, {PASTEL['accent']}, {PASTEL['blue']}) !important;
        color: {PASTEL['text']} !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }}

    /* Botones secundarios */
    .stButton > button {{
        background: {PASTEL['card']} !important;
        color: {PASTEL['text']} !important;
        border: 1.5px solid {PASTEL['card_border']} !important;
        border-radius: 8px !important;
        font-weight: 500 !important;
    }}

    /* Slider */
    .stSlider > div > div > div > div {{
        background: {PASTEL['accent']} !important;
    }}

    /* Dataframe */
    .stDataFrame {{
        background: {PASTEL['card']};
        border-radius: 10px;
    }}

    /* Alertas */
    .stSuccess, .stInfo, .stWarning, .stError {{
        border-radius: 10px !important;
    }}

    /* Divider */
    hr {{
        border-color: {PASTEL['divider']} !important;
    }}

    /* Selectbox label */
    label {{
        color: {PASTEL['subtext']} !important;
        font-size: 13px !important;
    }}
</style>
"""


# ---------------------------------------------------------------------------
# Inicialización del estado de sesión
# ---------------------------------------------------------------------------

def _init_session_state() -> None:
    if "simulator" not in st.session_state:
        st.session_state.simulator = CICDSimulator()
    if "pipeline_running" not in st.session_state:
        st.session_state.pipeline_running = False
    if "last_result" not in st.session_state:
        st.session_state.last_result = None
    if "log_level_filter" not in st.session_state:
        st.session_state.log_level_filter = "ALL"
    if "log_keyword" not in st.session_state:
        st.session_state.log_keyword = ""
    if "deploy_author" not in st.session_state:
        st.session_state.deploy_author = "DevOps"


# ---------------------------------------------------------------------------
# Sección 1: Panel de Agentes
# ---------------------------------------------------------------------------

def _render_agents_panel(simulator: CICDSimulator) -> None:
    st.subheader("🖥️ Agentes de Ejecución")
    agents = simulator.agents.get_all_agents()
    cols = st.columns(len(agents))

    for col, agent in zip(cols, agents):
        with col:
            os_icon = AGENT_OS_ICONS.get(agent.os_name, "💻")
            is_busy = agent.status == STATUS_BUSY
            border_color = PASTEL["busy_border"] if is_busy else PASTEL["idle_border"]
            bg_color = "#fff0f3" if is_busy else "#f0fff8"
            status_dot = "🔴" if is_busy else "🟢"
            status_label = "OCUPADO" if is_busy else "LIBRE"
            status_color = PASTEL["log_error"] if is_busy else PASTEL["log_success"]
            job_info = (
                f"<div style='font-size:11px;color:{PASTEL['subtext']};margin-top:4px;'>"
                f"📌 {agent.current_job}</div>"
                if agent.current_job
                else f"<div style='font-size:11px;color:{PASTEL['subtext']};margin-top:4px;'>Sin trabajo</div>"
            )

            st.markdown(
                f"""
                <div style='border:2px solid {border_color};border-radius:14px;padding:14px;
                            background:{bg_color};text-align:center;min-height:150px;
                            box-shadow:0 2px 8px rgba(180,160,220,0.15);'>
                    <div style='font-size:32px;margin-bottom:4px;'>{os_icon}</div>
                    <div style='font-weight:700;color:{PASTEL["text"]};font-size:13px;'>{agent.name}</div>
                    <div style='font-size:11px;color:{PASTEL["subtext"]};margin-bottom:6px;'>{agent.os_name}</div>
                    <div style='font-size:13px;'>
                        {status_dot}
                        <span style='font-size:11px;color:{status_color};font-weight:600;'>{status_label}</span>
                    </div>
                    {job_info}
                </div>
                """,
                unsafe_allow_html=True,
            )


# ---------------------------------------------------------------------------
# Sección 2: Cola de Trabajos
# ---------------------------------------------------------------------------

def _render_job_queue(simulator: CICDSimulator) -> None:
    st.subheader("📋 Cola de Trabajos")

    col_form, col_table = st.columns([1, 2])

    with col_form:
        st.markdown(
            f"<div style='font-weight:600;color:{PASTEL['text']};margin-bottom:8px;'>Encolar nuevo trabajo</div>",
            unsafe_allow_html=True,
        )
        with st.form("enqueue_form", clear_on_submit=True):
            dev_name = st.text_input("Desarrollador", placeholder="Ej: Ana García")
            branch = st.text_input("Rama", placeholder="Ej: feature/login")
            target_os = st.selectbox("OS preferido", options=AGENT_OS_LIST + ["Cualquiera"])
            submitted = st.form_submit_button("➕ Encolar Job")

            if submitted:
                if not dev_name.strip() or not branch.strip():
                    st.error("Nombre y rama son obligatorios.")
                else:
                    os_choice = "" if target_os == "Cualquiera" else target_os
                    simulator.enqueue_job(dev_name.strip(), branch.strip(), os_choice)
                    st.success(f"Job encolado para {dev_name} en '{branch}'")
                    st.rerun()

    with col_table:
        queue_jobs = simulator.job_queue.get_all_jobs()
        queue_size = len(queue_jobs)

        st.markdown(
            f"""
            <div style='display:flex;gap:12px;margin-bottom:10px;'>
                <div style='background:{PASTEL["card"]};border:1.5px solid {PASTEL["card_border"]};
                            border-radius:10px;padding:8px 16px;text-align:center;'>
                    <div style='font-size:22px;font-weight:700;color:{PASTEL["text"]};'>{queue_size}</div>
                    <div style='font-size:11px;color:{PASTEL["subtext"]};'>en cola</div>
                </div>
                <div style='background:{PASTEL["card"]};border:1.5px solid {PASTEL["card_border"]};
                            border-radius:10px;padding:8px 16px;text-align:center;'>
                    <div style='font-size:22px;font-weight:700;color:{PASTEL["text"]};'>~{queue_size * 5}s</div>
                    <div style='font-size:11px;color:{PASTEL["subtext"]};'>espera est.</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if queue_jobs:
            table_data = [
                {
                    "ID": job.job_id,
                    "Desarrollador": job.developer_name,
                    "Rama": job.branch,
                    "OS Preferido": job.target_os or "Cualquiera",
                    "Hora": job.timestamp.strftime("%H:%M:%S"),
                }
                for job in queue_jobs
            ]
            st.dataframe(table_data, use_container_width=True, hide_index=True)
        else:
            st.info("La cola está vacía.")


# ---------------------------------------------------------------------------
# Sección 3: Etapas del Pipeline
# ---------------------------------------------------------------------------

def _render_pipeline_stages(simulator: CICDSimulator) -> None:
    st.subheader("🔧 Etapas del Pipeline")

    stages = simulator.pipeline_runner.stages.get_all_stages()
    cols = st.columns(len(stages))

    color_map = {
        STAGE_PENDING: (PASTEL["stage_pending"], PASTEL["subtext"]),
        STAGE_RUNNING: (PASTEL["stage_running"], "#b08000"),
        STAGE_SUCCESS: (PASTEL["stage_success"], "#2a7a50"),
        STAGE_FAILED:  (PASTEL["stage_failed"],  "#a03040"),
    }

    for col, stage in zip(cols, stages):
        with col:
            icon = STATUS_ICONS.get(stage.status, "⏳")
            bg, text_color = color_map.get(stage.status, (PASTEL["stage_pending"], PASTEL["subtext"]))
            duration_text = f"{stage.duration:.1f}s" if stage.duration else "—"

            st.markdown(
                f"""
                <div style='border:2px solid {bg};border-radius:12px;padding:12px;
                            background:{bg};text-align:center;
                            box-shadow:0 2px 6px rgba(180,160,220,0.12);'>
                    <div style='font-size:24px;'>{icon}</div>
                    <div style='font-weight:700;color:{text_color};font-size:12px;margin-top:4px;'>{stage.name}</div>
                    <div style='font-size:11px;color:{text_color};opacity:0.8;'>{stage.status.upper()}</div>
                    <div style='font-size:11px;color:{text_color};opacity:0.6;margin-top:2px;'>⏱ {duration_text}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    result = simulator.pipeline_runner.pipeline_result
    if result == "success":
        st.success("✅ Pipeline completado exitosamente")
    elif result == "failed":
        st.error("❌ Pipeline falló — revisa los logs")


# ---------------------------------------------------------------------------
# Sección 4: Pila de Despliegues
# ---------------------------------------------------------------------------

def _render_deployment_stack(simulator: CICDSimulator) -> None:
    st.subheader("🚀 Despliegues en Producción")

    col_actions, col_stack = st.columns([1, 2])

    with col_actions:
        st.markdown(
            f"<div style='font-weight:600;color:{PASTEL['text']};margin-bottom:8px;'>Acciones de Despliegue</div>",
            unsafe_allow_html=True,
        )
        deploy_author = st.text_input("Desplegado por", value="DevOps", key="deploy_author_input")

        if st.button("🚀 Deploy Nueva Versión", use_container_width=True):
            author = deploy_author.strip() or "DevOps"
            simulator.push_manual_deployment(author)
            st.success("Nueva versión desplegada.")
            st.rerun()

        st.markdown(
            f"<hr style='border-color:{PASTEL['divider']};margin:12px 0;'>",
            unsafe_allow_html=True,
        )

        if st.button("🚨 Emergency Rollback", use_container_width=True, type="primary"):
            reverted, restored = simulator.rollback()
            if reverted and restored:
                st.warning(f"Rollback: {reverted} → {restored}")
                st.rerun()
            else:
                st.error("No hay versión anterior para restaurar.")

        current_version = simulator.get_current_production_version()
        if current_version:
            st.markdown(
                f"""
                <div style='margin-top:14px;padding:12px;border-radius:12px;
                            background:{PASTEL["deploy_current"]};
                            border:2px solid {PASTEL["idle_border"]};text-align:center;'>
                    <div style='font-size:11px;color:{PASTEL["subtext"]};letter-spacing:1px;'>PRODUCCIÓN ACTUAL</div>
                    <div style='font-size:24px;font-weight:800;color:#2a7a50;margin-top:2px;'>{current_version}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.info("Sin versión en producción.")

    with col_stack:
        st.markdown(
            f"<div style='font-weight:600;color:{PASTEL['text']};margin-bottom:8px;'>Historial de Despliegues</div>",
            unsafe_allow_html=True,
        )
        deployments = simulator.deployment_stack.get_all_deployments()

        if not deployments:
            st.info("No hay despliegues registrados.")
        else:
            for idx, dep in enumerate(deployments):
                is_current = idx == 0
                bg = PASTEL["deploy_current"] if is_current else PASTEL["deploy_old"]
                border = PASTEL["idle_border"] if is_current else PASTEL["card_border"]
                label = "🔝 ACTUAL" if is_current else f"#{idx + 1}"
                label_color = "#2a7a50" if is_current else PASTEL["subtext"]

                st.markdown(
                    f"""
                    <div style='border:2px solid {border};border-radius:10px;padding:10px 14px;
                                background:{bg};margin-bottom:8px;display:flex;
                                justify-content:space-between;align-items:center;'>
                        <div>
                            <span style='font-weight:700;color:{PASTEL["text"]};font-size:14px;'>{dep.version_tag}</span>
                            <span style='font-size:11px;color:{PASTEL["subtext"]};margin-left:8px;'>commit: {dep.commit_hash}</span>
                        </div>
                        <div style='text-align:right;'>
                            <div style='font-size:11px;color:{PASTEL["subtext"]};'>{dep.deployed_by}</div>
                            <div style='font-size:11px;color:{PASTEL["subtext"]};'>{dep.timestamp.strftime("%H:%M:%S")}</div>
                        </div>
                        <div style='font-size:11px;color:{label_color};font-weight:700;'>{label}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


# ---------------------------------------------------------------------------
# Sección 5: Consola de Logs
# ---------------------------------------------------------------------------

def _render_log_console(simulator: CICDSimulator) -> None:
    st.subheader("📟 Consola de Logs")

    col_level, col_search, col_clear = st.columns([1, 2, 1])

    with col_level:
        level_filter = st.selectbox(
            "Filtrar por nivel",
            options=["ALL", LOG_INFO, LOG_WARNING, LOG_ERROR, LOG_SUCCESS],
            key="log_level_select",
        )

    with col_search:
        keyword = st.text_input(
            "Buscar en logs",
            placeholder="Ej: Deploy, error, JOB-0001",
            key="log_search",
        )

    with col_clear:
        st.markdown("<div style='margin-top:28px;'>", unsafe_allow_html=True)
        if st.button("🗑️ Limpiar Logs", use_container_width=True):
            simulator.pipeline_runner.log_manager.clear()
            st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)

    filtered_entries = simulator.pipeline_runner.log_manager.filter_and_search(
        level=level_filter, keyword=keyword
    )

    total = len(simulator.pipeline_runner.log_manager)
    st.markdown(
        f"<div style='font-size:12px;color:{PASTEL['subtext']};margin-bottom:6px;'>"
        f"Mostrando <b>{len(filtered_entries)}</b> de <b>{total}</b> entradas</div>",
        unsafe_allow_html=True,
    )

    log_color_map = {
        LOG_INFO:    PASTEL["log_info"],
        LOG_WARNING: PASTEL["log_warn"],
        LOG_ERROR:   PASTEL["log_error"],
        LOG_SUCCESS: PASTEL["log_success"],
    }

    c_divider  = PASTEL["divider"]
    c_subtext  = PASTEL["subtext"]
    c_text     = PASTEL["text"]

    log_lines_html = ""
    for entry in reversed(filtered_entries):
        color = log_color_map.get(entry.level, c_text)
        ts = entry.timestamp.strftime("%H:%M:%S")
        log_lines_html += (
            f"<div style='margin-bottom:4px;padding:3px 0;border-bottom:1px solid {c_divider};'>"
            f"<span style='color:{c_subtext};font-size:11px;'>[{ts}]</span> "
            f"<span style='color:{color};font-weight:700;font-size:11px;'>[{entry.level}]</span> "
            f"<span style='color:{c_subtext};font-size:11px;'>[{entry.stage}]</span> "
            f"<span style='color:{c_text};font-size:12px;'>{entry.message}</span>"
            f"</div>"
        )

    if not log_lines_html:
        log_lines_html = f"<div style='color:{c_subtext};font-size:12px;'>Sin entradas de log.</div>"

    st.markdown(
        f"""
        <div style='background:{PASTEL["console_bg"]};border:1.5px solid {PASTEL["console_border"]};
                    border-radius:12px;padding:16px;height:320px;overflow-y:auto;
                    font-family:monospace;line-height:1.7;'>
            {log_lines_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Controles del Pipeline
# ---------------------------------------------------------------------------

def _render_pipeline_controls(simulator: CICDSimulator) -> None:
    st.subheader("⚙️ Control del Pipeline")

    col_run, col_config = st.columns([2, 1])

    with col_run:
        is_running = st.session_state.pipeline_running
        queue_empty = simulator.job_queue.is_empty
        all_busy = simulator.agents.find_idle_agent() is None

        if is_running:
            st.warning("🔄 Pipeline en ejecución... Por favor espera.")
        elif queue_empty:
            st.info("Cola vacía. Encola un trabajo para ejecutar el pipeline.")
        elif all_busy:
            st.warning("Todos los agentes están ocupados.")
        else:
            if st.button("▶️ Ejecutar Siguiente Job", use_container_width=True, type="primary"):
                _run_pipeline_sync(simulator)

    with col_config:
        failure_prob = st.slider(
            "Probabilidad de fallo (%)",
            min_value=0, max_value=100,
            value=int(simulator.pipeline_runner.failure_probability * 100),
            step=5,
        )
        simulator.pipeline_runner.failure_probability = failure_prob / 100.0


def _run_pipeline_sync(simulator: CICDSimulator) -> None:
    st.session_state.pipeline_running = True

    with st.spinner("Ejecutando pipeline..."):
        result = simulator.process_next_job()

    st.session_state.pipeline_running = False

    if result is None:
        st.warning("No se pudo procesar el trabajo (cola vacía o sin agentes).")
    else:
        job, success = result
        if success:
            st.success(f"✅ Pipeline exitoso para {job.job_id}")
        else:
            st.error(f"❌ Pipeline fallido para {job.job_id}")

    st.rerun()


# ---------------------------------------------------------------------------
# Layout principal
# ---------------------------------------------------------------------------

def main() -> None:
    st.set_page_config(
        page_title=APP_TITLE,
        page_icon=APP_ICON,
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

    _init_session_state()
    simulator: CICDSimulator = st.session_state.simulator

    # Encabezado
    st.markdown(
        f"""
        <div style='text-align:center;padding:20px 0 10px 0;
                    background:linear-gradient(135deg,{PASTEL["header_bg"]},{PASTEL["blue"]}22);
                    border-radius:16px;margin-bottom:8px;
                    border:1.5px solid {PASTEL["card_border"]};'>
            <div style='font-size:36px;'>⚙️</div>
            <h1 style='color:{PASTEL["text"]};margin:4px 0;font-size:26px;font-weight:800;'>
                CI/CD Pipeline Simulator
            </h1>
            <p style='color:{PASTEL["subtext"]};margin:0;font-size:13px;'>
                Simulador de pipelines de integración y despliegue continuo
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()
    _render_agents_panel(simulator)

    st.divider()
    col_queue, col_ctrl = st.columns([3, 2])
    with col_queue:
        _render_job_queue(simulator)
    with col_ctrl:
        _render_pipeline_controls(simulator)

    st.divider()
    _render_pipeline_stages(simulator)

    st.divider()
    _render_deployment_stack(simulator)

    st.divider()
    _render_log_console(simulator)

    st.markdown(
        f"""
        <div style='text-align:center;padding:16px 0;color:{PASTEL["subtext"]};font-size:12px;'>
            CI/CD Pipeline Simulator — Construido con Python + Streamlit 🌸
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()

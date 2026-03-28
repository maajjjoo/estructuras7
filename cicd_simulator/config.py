"""
Módulo de configuración y constantes para el simulador CI/CD.
Centraliza todos los valores de configuración para evitar números mágicos.
"""

# Configuración de agentes de ejecución
AGENT_NAMES = ["Ubuntu-Agent", "Windows-Agent", "macOS-Agent", "Alpine-Agent"]
AGENT_OS_LIST = ["Ubuntu 22.04", "Windows Server 2022", "macOS Ventura", "Alpine Linux 3.18"]
AGENT_OS_ICONS = {
    "Ubuntu 22.04": "🐧",
    "Windows Server 2022": "🪟",
    "macOS Ventura": "🍎",
    "Alpine Linux 3.18": "🏔️",
}
AGENT_COUNT = 4

# Estados de los agentes
STATUS_IDLE = "idle"
STATUS_BUSY = "busy"

# Estados de las etapas del pipeline
STAGE_PENDING = "pending"
STAGE_RUNNING = "running"
STAGE_SUCCESS = "success"
STAGE_FAILED = "failed"

# Etapas del pipeline en orden
PIPELINE_STAGES = [
    "Checkout",
    "Install Dependencies",
    "Linter",
    "Unit Tests",
    "Deploy",
]

# Configuración de simulación
DEFAULT_FAILURE_PROBABILITY = 0.15  # 15% de probabilidad de fallo por etapa
MIN_STAGE_DURATION = 2              # Duración mínima de etapa en segundos
MAX_STAGE_DURATION = 8              # Duración máxima de etapa en segundos

# Niveles de log
LOG_INFO = "INFO"
LOG_WARNING = "WARNING"
LOG_ERROR = "ERROR"
LOG_SUCCESS = "SUCCESS"

# Iconos de estado para la UI
STATUS_ICONS = {
    STAGE_PENDING: "⏳",
    STAGE_RUNNING: "🔄",
    STAGE_SUCCESS: "✅",
    STAGE_FAILED: "❌",
}

AGENT_STATUS_ICONS = {
    STATUS_IDLE: "🟢",
    STATUS_BUSY: "🔴",
}

LOG_LEVEL_COLORS = {
    LOG_INFO: "#4fc3f7",
    LOG_WARNING: "#ffb74d",
    LOG_ERROR: "#ef5350",
    LOG_SUCCESS: "#66bb6a",
}

# Prefijo de versión para despliegues
VERSION_PREFIX = "v"
INITIAL_VERSION = "v0.0.0"

# Configuración de la interfaz
APP_TITLE = "CI/CD Pipeline Simulator"
APP_ICON = "⚙️"
REFRESH_INTERVAL = 2  # segundos entre recargas automáticas

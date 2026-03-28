"""
Módulo de modelos de datos para el simulador CI/CD.
Define las estructuras de datos principales usando dataclasses.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from config import STATUS_IDLE, STAGE_PENDING


@dataclass
class Job:
    """
    Representa un trabajo de CI/CD enviado por un desarrollador.
    Contiene toda la información necesaria para ejecutar el pipeline.
    """
    job_id: str
    developer_name: str
    branch: str
    timestamp: datetime
    target_os: str
    assigned_agent: Optional[str] = None

    def __str__(self) -> str:
        """Retorna representación legible del trabajo."""
        return f"Job[{self.job_id}] by {self.developer_name} on {self.branch}"


@dataclass
class Deployment:
    """
    Representa una versión desplegada en producción.
    Se almacena en la pila de despliegues para soporte de rollback.
    """
    version_tag: str
    timestamp: datetime
    commit_hash: str
    deployed_by: str

    def __str__(self) -> str:
        """Retorna representación legible del despliegue."""
        return f"Deployment[{self.version_tag}] by {self.deployed_by} at {self.timestamp.strftime('%H:%M:%S')}"


@dataclass
class LogEntry:
    """
    Representa una entrada en el registro de eventos del pipeline.
    Incluye nivel, etapa y mensaje para filtrado y búsqueda.
    """
    timestamp: datetime
    level: str
    stage: str
    message: str

    def __str__(self) -> str:
        """Retorna representación formateada de la entrada de log."""
        ts = self.timestamp.strftime("%H:%M:%S")
        return f"[{ts}] [{self.level}] [{self.stage}] {self.message}"


@dataclass
class Stage:
    """
    Representa una etapa del pipeline de CI/CD.
    Contiene estado, duración y referencia al siguiente nodo en la lista enlazada.
    """
    name: str
    status: str = field(default=STAGE_PENDING)
    duration: Optional[float] = None

    def __str__(self) -> str:
        """Retorna representación legible de la etapa."""
        dur = f" ({self.duration:.1f}s)" if self.duration else ""
        return f"Stage[{self.name}] - {self.status}{dur}"


@dataclass
class AgentInfo:
    """
    Representa la información de un agente de ejecución virtual.
    Encapsula nombre, sistema operativo, estado y trabajo actual.
    """
    name: str
    os_name: str
    status: str = field(default=STATUS_IDLE)
    current_job: Optional[str] = None

    def __str__(self) -> str:
        """Retorna representación legible del agente."""
        return f"Agent[{self.name}] ({self.os_name}) - {self.status}"

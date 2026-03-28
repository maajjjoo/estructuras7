"""
Módulo del motor de pipeline CI/CD.
Contiene la lógica de negocio para ejecución de pipelines, gestión de agentes y programación de trabajos.
"""

import random
import time
import uuid
from datetime import datetime
from typing import Optional

from models import Job, Deployment, LogEntry, Stage
from data_structures import AgentArray, JobQueue, DeploymentStack, PipelineStageList
from exceptions import QueueEmptyError, StackEmptyError
from config import (
    DEFAULT_FAILURE_PROBABILITY,
    MIN_STAGE_DURATION, MAX_STAGE_DURATION,
    LOG_INFO, LOG_WARNING, LOG_ERROR, LOG_SUCCESS,
    STAGE_RUNNING, STAGE_SUCCESS, STAGE_FAILED,
    STATUS_IDLE, VERSION_PREFIX,
)


class LogManager:
    """
    Gestor del registro de eventos del pipeline.
    Usa una lista nativa de Python para acumular entradas de log.
    """

    def __init__(self) -> None:
        """Inicializa el gestor con una lista de logs vacía."""
        self._logs: list[LogEntry] = []

    @property
    def entries(self) -> list[LogEntry]:
        """Retorna todas las entradas de log."""
        return list(self._logs)

    def add(self, level: str, stage: str, message: str) -> None:
        """
        Agrega una nueva entrada al registro.

        Args:
            level: Nivel del log (INFO/WARNING/ERROR/SUCCESS).
            stage: Etapa del pipeline que generó el evento.
            message: Mensaje descriptivo del evento.
        """
        entry = LogEntry(
            timestamp=datetime.now(),
            level=level,
            stage=stage,
            message=message,
        )
        self._logs.append(entry)

    def filter_by_level(self, level: str) -> list[LogEntry]:
        """
        Filtra entradas por nivel de log.

        Args:
            level: Nivel a filtrar.

        Returns:
            Lista de entradas que coinciden con el nivel.
        """
        return [entry for entry in self._logs if entry.level == level]

    def search(self, keyword: str) -> list[LogEntry]:
        """
        Busca entradas que contengan la palabra clave en el mensaje.

        Args:
            keyword: Palabra clave a buscar.

        Returns:
            Lista de entradas que contienen la palabra clave.
        """
        keyword_lower = keyword.lower()
        return [entry for entry in self._logs if keyword_lower in entry.message.lower()]

    def filter_and_search(self, level: Optional[str], keyword: str) -> list[LogEntry]:
        """
        Combina filtro por nivel y búsqueda por palabra clave.

        Args:
            level: Nivel a filtrar (None para todos los niveles).
            keyword: Palabra clave a buscar (vacío para sin filtro).

        Returns:
            Lista de entradas que cumplen ambos criterios.
        """
        results = self._logs
        if level and level != "ALL":
            results = [e for e in results if e.level == level]
        if keyword.strip():
            results = [e for e in results if keyword.lower() in e.message.lower()]
        return results

    def clear(self) -> None:
        """Limpia todos los registros de log."""
        self._logs.clear()

    def __len__(self) -> int:
        """Retorna la cantidad de entradas de log."""
        return len(self._logs)


class VersionGenerator:
    """
    Generador de versiones semánticas para despliegues.
    Incrementa automáticamente el número de parche.
    """

    def __init__(self) -> None:
        """Inicializa el generador en la versión 1.0.0."""
        self._major: int = 1
        self._minor: int = 0
        self._patch: int = 0

    def next_version(self) -> str:
        """
        Genera y retorna la siguiente versión semántica.

        Returns:
            Cadena de versión en formato vMAJOR.MINOR.PATCH.
        """
        version = f"{VERSION_PREFIX}{self._major}.{self._minor}.{self._patch}"
        self._patch += 1
        if self._patch > 9:
            self._patch = 0
            self._minor += 1
        if self._minor > 9:
            self._minor = 0
            self._major += 1
        return version

    def current_label(self) -> str:
        """Retorna la versión actual sin incrementar."""
        return f"{VERSION_PREFIX}{self._major}.{self._minor}.{self._patch}"


class PipelineRunner:
    """
    Motor principal del pipeline CI/CD.
    Coordina la ejecución de etapas, gestión de agentes y registro de eventos.
    """

    def __init__(self, failure_probability: float = DEFAULT_FAILURE_PROBABILITY) -> None:
        """
        Inicializa el motor del pipeline con todas sus dependencias.

        Args:
            failure_probability: Probabilidad de fallo por etapa (0.0 a 1.0).
        """
        self._failure_probability: float = failure_probability
        self._stages: PipelineStageList = PipelineStageList()
        self._log_manager: LogManager = LogManager()
        self._version_generator: VersionGenerator = VersionGenerator()
        self._is_running: bool = False
        self._current_job: Optional[Job] = None
        self._pipeline_result: Optional[str] = None  # "success" | "failed" | None

    @property
    def stages(self) -> PipelineStageList:
        """Retorna la lista de etapas del pipeline."""
        return self._stages

    @property
    def log_manager(self) -> LogManager:
        """Retorna el gestor de logs."""
        return self._log_manager

    @property
    def is_running(self) -> bool:
        """Retorna True si el pipeline está en ejecución."""
        return self._is_running

    @property
    def pipeline_result(self) -> Optional[str]:
        """Retorna el resultado del último pipeline ejecutado."""
        return self._pipeline_result

    @property
    def failure_probability(self) -> float:
        """Retorna la probabilidad de fallo configurada."""
        return self._failure_probability

    @failure_probability.setter
    def failure_probability(self, value: float) -> None:
        """
        Establece la probabilidad de fallo.

        Args:
            value: Valor entre 0.0 y 1.0.
        """
        if not 0.0 <= value <= 1.0:
            raise ValueError("La probabilidad de fallo debe estar entre 0.0 y 1.0")
        self._failure_probability = value

    def run_pipeline(self, job: Job) -> bool:
        """
        Ejecuta el pipeline completo para un trabajo dado.
        Simula cada etapa con duración aleatoria y posibilidad de fallo.

        Args:
            job: Trabajo a ejecutar.

        Returns:
            True si todas las etapas completaron con éxito, False si alguna falló.
        """
        self._is_running = True
        self._current_job = job
        self._pipeline_result = None
        self._stages.reset()

        self._log_manager.add(
            LOG_INFO, "Pipeline",
            f"Iniciando pipeline para {job} en agente {job.assigned_agent}"
        )

        all_stages = self._stages.get_all_stages()
        pipeline_success = True

        for stage in all_stages:
            # Marcar etapa como en ejecución
            self._stages.update_stage(stage.name, STAGE_RUNNING)
            self._log_manager.add(LOG_INFO, stage.name, f"Iniciando etapa: {stage.name}")

            # Simular duración de la etapa
            duration = random.uniform(MIN_STAGE_DURATION, MAX_STAGE_DURATION)
            time.sleep(duration)

            # Determinar si la etapa falla
            stage_failed = random.random() < self._failure_probability

            if stage_failed:
                self._stages.update_stage(stage.name, STAGE_FAILED, duration)
                self._log_manager.add(
                    LOG_ERROR, stage.name,
                    f"Etapa '{stage.name}' FALLÓ después de {duration:.1f}s — Pipeline detenido."
                )
                pipeline_success = False
                break
            else:
                self._stages.update_stage(stage.name, STAGE_SUCCESS, duration)
                self._log_manager.add(
                    LOG_SUCCESS, stage.name,
                    f"Etapa '{stage.name}' completada exitosamente en {duration:.1f}s"
                )

        self._is_running = False
        self._pipeline_result = "success" if pipeline_success else "failed"

        if pipeline_success:
            self._log_manager.add(
                LOG_SUCCESS, "Pipeline",
                f"Pipeline completado exitosamente para {job.branch}"
            )
        else:
            self._log_manager.add(
                LOG_ERROR, "Pipeline",
                f"Pipeline fallido para {job.branch} — revisar logs de error"
            )

        return pipeline_success

    def reset_stages(self) -> None:
        """Reinicia todas las etapas al estado pendiente."""
        self._stages.reset()
        self._pipeline_result = None


class CICDSimulator:
    """
    Simulador principal de CI/CD que integra todos los componentes.
    Gestiona agentes, cola de trabajos, pila de despliegues y ejecución de pipelines.
    """

    def __init__(self) -> None:
        """Inicializa el simulador con todos sus componentes."""
        self._agents: AgentArray = AgentArray()
        self._job_queue: JobQueue = JobQueue()
        self._deployment_stack: DeploymentStack = DeploymentStack()
        self._pipeline_runner: PipelineRunner = PipelineRunner()
        self._version_generator: VersionGenerator = VersionGenerator()
        self._job_counter: int = 0

    @property
    def agents(self) -> AgentArray:
        """Retorna el arreglo de agentes."""
        return self._agents

    @property
    def job_queue(self) -> JobQueue:
        """Retorna la cola de trabajos."""
        return self._job_queue

    @property
    def deployment_stack(self) -> DeploymentStack:
        """Retorna la pila de despliegues."""
        return self._deployment_stack

    @property
    def pipeline_runner(self) -> PipelineRunner:
        """Retorna el motor del pipeline."""
        return self._pipeline_runner

    def enqueue_job(self, developer_name: str, branch: str, target_os: str) -> Job:
        """
        Crea y encola un nuevo trabajo de CI/CD.

        Args:
            developer_name: Nombre del desarrollador que envía el código.
            branch: Rama del repositorio a procesar.
            target_os: Sistema operativo preferido para el agente.

        Returns:
            El trabajo creado y encolado.
        """
        self._job_counter += 1
        job = Job(
            job_id=f"JOB-{self._job_counter:04d}",
            developer_name=developer_name,
            branch=branch,
            timestamp=datetime.now(),
            target_os=target_os,
        )
        self._job_queue.enqueue(job)
        self._pipeline_runner.log_manager.add(
            LOG_INFO, "Queue",
            f"Trabajo {job.job_id} encolado por {developer_name} en rama '{branch}'"
        )
        return job

    def process_next_job(self) -> Optional[tuple[Job, bool]]:
        """
        Procesa el siguiente trabajo en la cola si hay un agente disponible.
        Ejecuta el pipeline completo y actualiza el estado del agente.

        Returns:
            Tupla (Job, bool) con el trabajo procesado y si fue exitoso, o None si no hay trabajo/agente.
        """
        if self._job_queue.is_empty:
            self._pipeline_runner.log_manager.add(
                LOG_WARNING, "Scheduler",
                "No hay trabajos en la cola para procesar."
            )
            return None

        agent = self._agents.find_idle_agent()
        if agent is None:
            self._pipeline_runner.log_manager.add(
                LOG_WARNING, "Scheduler",
                "Todos los agentes están ocupados. Trabajo en espera."
            )
            return None

        job = self._job_queue.dequeue()
        job.assigned_agent = agent.name
        self._agents.assign_job(agent.name, job.job_id)

        self._pipeline_runner.log_manager.add(
            LOG_INFO, "Scheduler",
            f"Trabajo {job.job_id} asignado al agente {agent.name}"
        )

        # Ejecutar el pipeline
        success = self._pipeline_runner.run_pipeline(job)

        # Liberar el agente al terminar
        self._agents.release_agent(agent.name)

        # Si fue exitoso, crear un nuevo despliegue
        if success:
            self._push_deployment(job)

        return job, success

    def _push_deployment(self, job: Job) -> None:
        """
        Crea y apila un nuevo despliegue tras un pipeline exitoso.

        Args:
            job: Trabajo que generó el despliegue exitoso.
        """
        version = self._version_generator.next_version()
        commit_hash = uuid.uuid4().hex[:8]
        deployment = Deployment(
            version_tag=version,
            timestamp=datetime.now(),
            commit_hash=commit_hash,
            deployed_by=job.developer_name,
        )
        self._deployment_stack.push(deployment)
        self._pipeline_runner.log_manager.add(
            LOG_SUCCESS, "Deploy",
            f"Versión {version} desplegada en producción (commit: {commit_hash})"
        )

    def push_manual_deployment(self, developer_name: str) -> Deployment:
        """
        Crea y apila un despliegue manual sin ejecutar el pipeline.

        Args:
            developer_name: Nombre del desarrollador que realiza el despliegue.

        Returns:
            El despliegue creado.
        """
        version = self._version_generator.next_version()
        commit_hash = uuid.uuid4().hex[:8]
        deployment = Deployment(
            version_tag=version,
            timestamp=datetime.now(),
            commit_hash=commit_hash,
            deployed_by=developer_name,
        )
        self._deployment_stack.push(deployment)
        self._pipeline_runner.log_manager.add(
            LOG_SUCCESS, "Deploy",
            f"Despliegue manual: versión {version} por {developer_name} (commit: {commit_hash})"
        )
        return deployment

    def rollback(self) -> tuple[Optional[str], Optional[str]]:
        """
        Realiza un rollback al despliegue anterior.

        Returns:
            Tupla (versión_revertida, versión_restaurada) o (None, None) si no es posible.
        """
        if self._deployment_stack.size < 2:
            self._pipeline_runner.log_manager.add(
                LOG_WARNING, "Rollback",
                "No hay versión anterior disponible para rollback."
            )
            return None, None

        reverted = self._deployment_stack.pop()
        restored = self._deployment_stack.peek()

        self._pipeline_runner.log_manager.add(
            LOG_WARNING, "Rollback",
            f"🚨 ROLLBACK: Revertida versión {reverted.version_tag} → Restaurada {restored.version_tag}"
        )
        return reverted.version_tag, restored.version_tag

    def get_current_production_version(self) -> Optional[str]:
        """
        Retorna la versión actualmente en producción.

        Returns:
            Tag de versión actual o None si no hay despliegues.
        """
        if self._deployment_stack.is_empty:
            return None
        return self._deployment_stack.peek().version_tag

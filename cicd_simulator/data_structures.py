"""
Módulo de estructuras de datos personalizadas para el simulador CI/CD.
Implementa Array, Queue, Stack y SinglyLinkedList desde cero.
"""

from typing import Optional, Iterator, Any
from datetime import datetime

from exceptions import QueueEmptyError, StackEmptyError, AgentArrayFullError
from models import AgentInfo, Job, Deployment, Stage
from config import (
    AGENT_COUNT, AGENT_NAMES, AGENT_OS_LIST,
    STATUS_IDLE, STATUS_BUSY,
    STAGE_PENDING, STAGE_SUCCESS, STAGE_FAILED, STAGE_RUNNING,
    PIPELINE_STAGES,
)


# ---------------------------------------------------------------------------
# Estructura 1: Arreglo de Agentes de Ejecución
# ---------------------------------------------------------------------------

class AgentArray:
    """
    Arreglo de tamaño fijo que representa los servidores de ejecución virtuales.
    Los agentes no pueden agregarse ni eliminarse; solo cambia su estado.
    """

    def __init__(self) -> None:
        """Inicializa el arreglo con los 4 agentes predefinidos."""
        self._capacity: int = AGENT_COUNT
        self._agents: list[AgentInfo] = [
            AgentInfo(name=AGENT_NAMES[i], os_name=AGENT_OS_LIST[i])
            for i in range(self._capacity)
        ]

    @property
    def capacity(self) -> int:
        """Retorna la capacidad fija del arreglo."""
        return self._capacity

    def get_agent(self, index: int) -> AgentInfo:
        """
        Retorna el agente en la posición indicada.

        Args:
            index: Índice del agente (0 a capacity-1).

        Raises:
            IndexError: Si el índice está fuera de rango.
        """
        if index < 0 or index >= self._capacity:
            raise IndexError(f"Índice {index} fuera de rango para arreglo de tamaño {self._capacity}")
        return self._agents[index]

    def find_idle_agent(self, preferred_os: Optional[str] = None) -> Optional[AgentInfo]:
        """
        Busca el primer agente disponible, priorizando el OS preferido.

        Args:
            preferred_os: Nombre del OS preferido para el trabajo.

        Returns:
            AgentInfo del primer agente idle encontrado, o None si todos están ocupados.
        """
        # Primero busca agente con el OS preferido
        if preferred_os:
            for agent in self._agents:
                if agent.status == STATUS_IDLE and preferred_os.lower() in agent.os_name.lower():
                    return agent
        # Si no hay coincidencia, retorna cualquier agente idle
        for agent in self._agents:
            if agent.status == STATUS_IDLE:
                return agent
        return None

    def assign_job(self, agent_name: str, job_id: str) -> None:
        """
        Asigna un trabajo a un agente específico y lo marca como ocupado.

        Args:
            agent_name: Nombre del agente a asignar.
            job_id: Identificador del trabajo a asignar.
        """
        for agent in self._agents:
            if agent.name == agent_name:
                agent.status = STATUS_BUSY
                agent.current_job = job_id
                return

    def release_agent(self, agent_name: str) -> None:
        """
        Libera un agente y lo marca como disponible.

        Args:
            agent_name: Nombre del agente a liberar.
        """
        for agent in self._agents:
            if agent.name == agent_name:
                agent.status = STATUS_IDLE
                agent.current_job = None
                return

    def get_all_agents(self) -> list[AgentInfo]:
        """Retorna una copia de la lista de todos los agentes."""
        return list(self._agents)

    def __len__(self) -> int:
        """Retorna la cantidad de agentes en el arreglo."""
        return self._capacity

    def __iter__(self) -> Iterator[AgentInfo]:
        """Permite iterar sobre los agentes del arreglo."""
        return iter(self._agents)

    def __str__(self) -> str:
        """Retorna representación legible del arreglo de agentes."""
        lines = [f"AgentArray (capacidad={self._capacity}):"]
        for agent in self._agents:
            lines.append(f"  {agent}")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Estructura 2: Cola de Recepción de Trabajos (nodos enlazados)
# ---------------------------------------------------------------------------

class _QueueNode:
    """Nodo interno de la cola enlazada."""

    def __init__(self, job: Job) -> None:
        """Inicializa el nodo con un trabajo y sin sucesor."""
        self.job: Job = job
        self.next: Optional["_QueueNode"] = None


class JobQueue:
    """
    Cola FIFO implementada con nodos enlazados para recepción de trabajos.
    Los trabajos esperan en orden hasta que un agente quede disponible.
    """

    def __init__(self) -> None:
        """Inicializa la cola vacía."""
        self._head: Optional[_QueueNode] = None
        self._tail: Optional[_QueueNode] = None
        self._size: int = 0

    @property
    def size(self) -> int:
        """Retorna la cantidad de trabajos en la cola."""
        return self._size

    @property
    def is_empty(self) -> bool:
        """Retorna True si la cola está vacía."""
        return self._size == 0

    def enqueue(self, job: Job) -> None:
        """
        Agrega un trabajo al final de la cola.

        Args:
            job: Trabajo a encolar.
        """
        new_node = _QueueNode(job)
        if self._tail is not None:
            self._tail.next = new_node
        self._tail = new_node
        if self._head is None:
            self._head = new_node
        self._size += 1

    def dequeue(self) -> Job:
        """
        Extrae y retorna el trabajo al frente de la cola.

        Raises:
            QueueEmptyError: Si la cola está vacía.

        Returns:
            El trabajo más antiguo en la cola.
        """
        if self.is_empty:
            raise QueueEmptyError("No hay trabajos en la cola para desencolar.")
        job = self._head.job
        self._head = self._head.next
        if self._head is None:
            self._tail = None
        self._size -= 1
        return job

    def peek(self) -> Job:
        """
        Retorna el trabajo al frente sin extraerlo.

        Raises:
            QueueEmptyError: Si la cola está vacía.
        """
        if self.is_empty:
            raise QueueEmptyError("La cola está vacía.")
        return self._head.job

    def get_all_jobs(self) -> list[Job]:
        """Retorna todos los trabajos en orden de llegada sin modificar la cola."""
        jobs: list[Job] = []
        current = self._head
        while current is not None:
            jobs.append(current.job)
            current = current.next
        return jobs

    def __len__(self) -> int:
        """Retorna la cantidad de trabajos en la cola."""
        return self._size

    def __iter__(self) -> Iterator[Job]:
        """Permite iterar sobre los trabajos de la cola."""
        current = self._head
        while current is not None:
            yield current.job
            current = current.next

    def __str__(self) -> str:
        """Retorna representación legible de la cola."""
        if self.is_empty:
            return "JobQueue: [vacía]"
        jobs_str = " -> ".join(str(job) for job in self)
        return f"JobQueue ({self._size}): {jobs_str}"


# ---------------------------------------------------------------------------
# Estructura 3: Pila de Rollback de Despliegues (nodos enlazados)
# ---------------------------------------------------------------------------

class _StackNode:
    """Nodo interno de la pila enlazada."""

    def __init__(self, deployment: Deployment) -> None:
        """Inicializa el nodo con un despliegue y sin predecesor."""
        self.deployment: Deployment = deployment
        self.below: Optional["_StackNode"] = None


class DeploymentStack:
    """
    Pila LIFO implementada con nodos enlazados para historial de despliegues.
    Permite rollback instantáneo al despliegue anterior.
    """

    def __init__(self) -> None:
        """Inicializa la pila vacía."""
        self._top: Optional[_StackNode] = None
        self._size: int = 0

    @property
    def size(self) -> int:
        """Retorna la cantidad de despliegues en la pila."""
        return self._size

    @property
    def is_empty(self) -> bool:
        """Retorna True si la pila está vacía."""
        return self._size == 0

    def push(self, deployment: Deployment) -> None:
        """
        Agrega un nuevo despliegue a la cima de la pila.

        Args:
            deployment: Despliegue a apilar.
        """
        new_node = _StackNode(deployment)
        new_node.below = self._top
        self._top = new_node
        self._size += 1

    def pop(self) -> Deployment:
        """
        Extrae y retorna el despliegue en la cima (rollback).

        Raises:
            StackEmptyError: Si la pila está vacía.

        Returns:
            El despliegue más reciente.
        """
        if self.is_empty:
            raise StackEmptyError("No hay despliegues en la pila para hacer rollback.")
        deployment = self._top.deployment
        self._top = self._top.below
        self._size -= 1
        return deployment

    def peek(self) -> Deployment:
        """
        Retorna el despliegue en la cima sin extraerlo.

        Raises:
            StackEmptyError: Si la pila está vacía.
        """
        if self.is_empty:
            raise StackEmptyError("La pila de despliegues está vacía.")
        return self._top.deployment

    def get_all_deployments(self) -> list[Deployment]:
        """Retorna todos los despliegues desde el más reciente al más antiguo."""
        deployments: list[Deployment] = []
        current = self._top
        while current is not None:
            deployments.append(current.deployment)
            current = current.below
        return deployments

    def __len__(self) -> int:
        """Retorna la cantidad de despliegues en la pila."""
        return self._size

    def __iter__(self) -> Iterator[Deployment]:
        """Permite iterar sobre los despliegues de más reciente a más antiguo."""
        current = self._top
        while current is not None:
            yield current.deployment
            current = current.below

    def __str__(self) -> str:
        """Retorna representación legible de la pila."""
        if self.is_empty:
            return "DeploymentStack: [vacía]"
        versions = " | ".join(d.version_tag for d in self)
        return f"DeploymentStack ({self._size}): TOP -> {versions}"


# ---------------------------------------------------------------------------
# Estructura 5: Lista Enlazada Simple — Etapas del Pipeline
# ---------------------------------------------------------------------------

class _StageNode:
    """Nodo de la lista enlazada simple que representa una etapa del pipeline."""

    def __init__(self, stage: Stage) -> None:
        """Inicializa el nodo con una etapa y sin sucesor."""
        self.stage: Stage = stage
        self.next: Optional["_StageNode"] = None


class PipelineStageList:
    """
    Lista enlazada simple que representa las etapas del pipeline en orden.
    Una etapa solo puede activarse si la anterior completó con éxito.
    """

    def __init__(self) -> None:
        """Inicializa la lista con las etapas predefinidas del pipeline."""
        self._head: Optional[_StageNode] = None
        self._size: int = 0
        self._build_default_stages()

    def _build_default_stages(self) -> None:
        """Construye la lista enlazada con las etapas predefinidas en orden."""
        for stage_name in PIPELINE_STAGES:
            self.append(Stage(name=stage_name))

    def append(self, stage: Stage) -> None:
        """
        Agrega una etapa al final de la lista.

        Args:
            stage: Etapa a agregar.
        """
        new_node = _StageNode(stage)
        if self._head is None:
            self._head = new_node
        else:
            current = self._head
            while current.next is not None:
                current = current.next
            current.next = new_node
        self._size += 1

    def reset(self) -> None:
        """Reinicia todas las etapas al estado pendiente para una nueva ejecución."""
        current = self._head
        while current is not None:
            current.stage.status = STAGE_PENDING
            current.stage.duration = None
            current = current.next

    def get_stage(self, name: str) -> Optional[Stage]:
        """
        Busca y retorna una etapa por nombre.

        Args:
            name: Nombre de la etapa a buscar.

        Returns:
            La etapa encontrada o None si no existe.
        """
        current = self._head
        while current is not None:
            if current.stage.name == name:
                return current.stage
            current = current.next
        return None

    def get_all_stages(self) -> list[Stage]:
        """Retorna todas las etapas en orden como lista."""
        stages: list[Stage] = []
        current = self._head
        while current is not None:
            stages.append(current.stage)
            current = current.next
        return stages

    def update_stage(self, name: str, status: str, duration: Optional[float] = None) -> None:
        """
        Actualiza el estado y duración de una etapa por nombre.

        Args:
            name: Nombre de la etapa a actualizar.
            status: Nuevo estado de la etapa.
            duration: Duración en segundos (opcional).
        """
        stage = self.get_stage(name)
        if stage is not None:
            stage.status = status
            if duration is not None:
                stage.duration = duration

    def __len__(self) -> int:
        """Retorna la cantidad de etapas en la lista."""
        return self._size

    def __iter__(self) -> Iterator[Stage]:
        """Permite iterar sobre las etapas de la lista."""
        current = self._head
        while current is not None:
            yield current.stage
            current = current.next

    def __str__(self) -> str:
        """Retorna representación legible de la lista de etapas."""
        stages_str = " -> ".join(str(stage) for stage in self)
        return f"PipelineStages: {stages_str}"

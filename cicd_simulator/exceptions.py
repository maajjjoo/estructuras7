"""
Módulo de excepciones personalizadas para el simulador CI/CD.
Define errores específicos del dominio para un manejo limpio de casos borde.
"""


class QueueEmptyError(Exception):
    """Se lanza cuando se intenta desencolar de una cola vacía."""
    pass


class StackEmptyError(Exception):
    """Se lanza cuando se intenta hacer pop de una pila vacía."""
    pass


class AgentNotFoundError(Exception):
    """Se lanza cuando no se encuentra un agente de ejecución."""
    pass


class AgentArrayFullError(Exception):
    """Se lanza cuando se intenta agregar un agente a un arreglo lleno."""
    pass


class PipelineStageError(Exception):
    """Se lanza cuando ocurre un error en una etapa del pipeline."""
    pass


class InvalidJobError(Exception):
    """Se lanza cuando un trabajo tiene datos inválidos."""
    pass

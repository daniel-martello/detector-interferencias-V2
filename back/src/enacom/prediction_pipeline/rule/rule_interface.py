from abc import ABC, abstractmethod
import numpy as np

class Rule(ABC):
    @abstractmethod
    def apply(self, signal: np.ndarray) -> int:
        """
        Aplica la regla sobre la señal (eje Y).
        Retorna (passed, message, metrics) donde:
        - passed: True si la señal cumple la regla (pasa)
        - message: texto explicativo
        - metrics: dict con métricas calculadas (opcional)
        """
        raise NotImplementedError

    @abstractmethod
    def computeConfidence(self, signal, prediction) -> float:
        """
        Retorna un valor de confianza (0.0 a 1.0) sobre la regla.
        """
        raise NotImplementedError
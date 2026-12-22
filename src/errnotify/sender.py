from abc import ABC, abstractmethod

from .problem import Problem


class BaseSender(ABC):
    @abstractmethod
    def send(self, problem: Problem) -> None:
        ...

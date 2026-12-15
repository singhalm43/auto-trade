from abc import ABC, abstractmethod
from typing import Any


class BaseAgent(ABC):
    name: str = "BaseAgent"
    role: str = "Generic trading agent"

    def __init__(self, demo_mode: bool = False) -> None:
        self.demo_mode = demo_mode

    @abstractmethod
    def run(self, context: dict[str, Any]) -> Any:
        """Execute the agent's analysis step and return a structured result."""
        raise NotImplementedError

from dataclasses import dataclass
from enum import Enum

class PortDir(Enum):
    INPUT = 0
    OUTPUT = 1

@dataclass
class Port:
    port_name: str
    port_dir: PortDir
    module_name: str
    back_pressure: bool = False

    def __hash__(self):
        """Make Port hashable based on its attributes."""
        return hash((self.port_name, self.port_dir, self.module_name, self.back_pressure))

    def __eq__(self, other):
        """Define equality for Port objects."""
        if not isinstance(other, Port):
            return False
        return (self.port_name == other.port_name and
                self.port_dir == other.port_dir and
                self.module_name == other.module_name and
                self.back_pressure == other.back_pressure)

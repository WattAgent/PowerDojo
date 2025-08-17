"""
Base classes for power electronic components.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any
import numpy as np


class PowerElectronicComponent(ABC):
    """Base class for all power electronic components."""
    
    def __init__(self, name: str, nodes: List[str], parameters: Dict[str, float]):
        """
        Initialize a power electronic component.
        
        Args:
            name: Unique identifier for the component
            nodes: List of node names this component connects to
            parameters: Dictionary of component parameters (e.g., resistance, inductance)
        """
        self.name = name
        self.nodes = nodes
        self.params = parameters
        self.state_variables = {}
        
    @abstractmethod
    def get_stamps(self, node_map: Dict[str, int], state_map: Dict[str, int]) -> Dict[str, np.ndarray]:
        """
        Generate matrix stamps for circuit analysis.
        
        Args:
            node_map: Mapping from node names to matrix indices
            state_map: Mapping from state variable names to matrix indices
            
        Returns:
            Dictionary containing matrix stamps for G, C, B, L matrices
        """
        pass
    
    @abstractmethod
    def update_state(self, state_vector: np.ndarray, input_vector: np.ndarray, t: float) -> None:
        """
        Update component state based on current solution.
        
        Args:
            state_vector: Current state vector
            input_vector: Current input vector
            t: Current time
        """
        pass
    
    def get_state_variables(self) -> Dict[str, float]:
        """Return current state variables."""
        return self.state_variables.copy()


class Resistor(PowerElectronicComponent):
    """Linear resistor component."""
    
    def __init__(self, name: str, nodes: List[str], resistance: float):
        super().__init__(name, nodes, {'R': resistance})
        
    def get_stamps(self, node_map: Dict[str, int], state_map: Dict[str, int]) -> Dict[str, np.ndarray]:
        """Generate matrix stamps for resistor."""
        n_nodes = len(node_map)
        G = np.zeros((n_nodes, n_nodes))
        
        if len(self.nodes) == 2:
            n1, n2 = self.nodes
            if n1 in node_map and n2 in node_map:
                i1, i2 = node_map[n1], node_map[n2]
                g = 1.0 / self.params['R']
                G[i1, i1] += g
                G[i1, i2] -= g
                G[i2, i1] -= g
                G[i2, i2] += g
        
        return {'G': G, 'C': None, 'B': None, 'L': None}
    
    def update_state(self, state_vector: np.ndarray, input_vector: np.ndarray, t: float) -> None:
        """Resistor has no state variables."""
        pass


class Inductor(PowerElectronicComponent):
    """Linear inductor component."""
    
    def __init__(self, name: str, nodes: List[str], inductance: float, initial_current: float = 0.0):
        super().__init__(name, nodes, {'L': inductance})
        self.state_variables = {'i_L': initial_current}
        
    def get_stamps(self, node_map: Dict[str, int], state_map: Dict[str, int]) -> Dict[str, np.ndarray]:
        """Generate matrix stamps for inductor."""
        n_nodes = len(node_map)
        n_states = len(state_map)
        
        G = np.zeros((n_nodes, n_nodes))
        C = np.zeros((n_nodes, n_nodes))
        B = np.zeros((n_nodes, n_states))
        L = np.zeros((n_states, n_nodes))
        
        if len(self.nodes) == 2:
            n1, n2 = self.nodes
            if n1 in node_map and n2 in node_map:
                i1, i2 = node_map[n1], node_map[n2]
                
                # Inductor stamps
                state_idx = state_map.get(f"{self.name}_i_L", -1)
                if state_idx >= 0:
                    B[i1, state_idx] = 1
                    B[i2, state_idx] = -1
                    L[state_idx, i1] = 1
                    L[state_idx, i2] = -1
        
        return {'G': G, 'C': C, 'B': B, 'L': L}
    
    def update_state(self, state_vector: np.ndarray, input_vector: np.ndarray, t: float) -> None:
        """Update inductor current."""
        state_name = f"{self.name}_i_L"
        if state_name in state_vector:
            self.state_variables['i_L'] = state_vector[state_name]


class Capacitor(PowerElectronicComponent):
    """Linear capacitor component."""
    
    def __init__(self, name: str, nodes: List[str], capacitance: float, initial_voltage: float = 0.0):
        super().__init__(name, nodes, {'C': capacitance})
        self.state_variables = {'v_C': initial_voltage}
        
    def get_stamps(self, node_map: Dict[str, int], state_map: Dict[str, int]) -> Dict[str, np.ndarray]:
        """Generate matrix stamps for capacitor."""
        n_nodes = len(node_map)
        
        G = np.zeros((n_nodes, n_nodes))
        C = np.zeros((n_nodes, n_nodes))
        
        if len(self.nodes) == 2:
            n1, n2 = self.nodes
            if n1 in node_map and n2 in node_map:
                i1, i2 = node_map[n1], node_map[n2]
                c = self.params['C']
                G[i1, i1] += c
                G[i1, i2] -= c
                G[i2, i1] -= c
                G[i2, i2] += c
        
        return {'G': G, 'C': None, 'B': None, 'L': None}
    
    def update_state(self, state_vector: np.ndarray, input_vector: np.ndarray, t: float) -> None:
        """Update capacitor voltage."""
        if len(self.nodes) == 2:
            n1, n2 = self.nodes
            # Voltage across capacitor
            if n1 in state_vector and n2 in state_vector:
                self.state_variables['v_C'] = state_vector[n1] - state_vector[n2]


class VoltageSource(PowerElectronicComponent):
    """Independent voltage source."""
    
    def __init__(self, name: str, nodes: List[str], voltage_func):
        super().__init__(name, nodes, {'v_func': voltage_func})
        
    def get_stamps(self, node_map: Dict[str, int], state_map: Dict[str, int]) -> Dict[str, np.ndarray]:
        """Generate matrix stamps for voltage source."""
        n_nodes = len(node_map)
        
        G = np.zeros((n_nodes, n_nodes))
        
        return {'G': G, 'C': None, 'B': None, 'L': None}
    
    def update_state(self, state_vector: np.ndarray, input_vector: np.ndarray, t: float) -> None:
        """Voltage source has no state variables."""
        pass
    
    def get_voltage(self, t: float) -> float:
        """Get voltage at time t."""
        return self.params['v_func'](t)


class IdealMOSFET(PowerElectronicComponent):
    """Ideal MOSFET switch."""
    
    def __init__(self, name: str, nodes: List[str], on_resistance: float = 1e-3):
        super().__init__(name, nodes, {'R_on': on_resistance})
        self.state = 0  # 0: off, 1: on
        
    def get_stamps(self, node_map: Dict[str, int], state_map: Dict[str, int]) -> Dict[str, np.ndarray]:
        """Generate matrix stamps for MOSFET."""
        n_nodes = len(node_map)
        G = np.zeros((n_nodes, n_nodes))
        
        if len(self.nodes) == 3:  # Drain, Source, Gate
            d, s, g = self.nodes
            if self.state == 1:  # ON state
                if d in node_map and s in node_map:
                    i_d, i_s = node_map[d], node_map[s]
                    g = 1.0 / self.params['R_on']
                    G[i_d, i_d] += g
                    G[i_d, i_s] -= g
                    G[i_s, i_d] -= g
                    G[i_s, i_s] += g
        
        return {'G': G, 'C': None, 'B': None, 'L': None}
    
    def update_state(self, state_vector: np.ndarray, input_vector: np.ndarray, t: float) -> None:
        """Update MOSFET state based on gate signal."""
        pass
    
    def set_state(self, state: int):
        """Set MOSFET state (0=off, 1=on)."""
        self.state = state
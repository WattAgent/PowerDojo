"""
Circuit class for power electronics simulation.
"""

from typing import List, Dict, Any, Tuple
import numpy as np
from scipy.integrate import solve_ivp

from ..components.base import PowerElectronicComponent


class Circuit:
    """
    A collection of components that defines a power electronics topology.
    
    This class automatically generates state-space equations for the circuit
    and provides methods for simulation.
    """
    
    def __init__(self, components: List[PowerElectronicComponent]):
        """
        Initialize a circuit with given components.
        
        Args:
            components: List of power electronic components
        """
        self.components = components
        self.nodes = self._extract_nodes()
        self.state_variables = self._extract_state_variables()
        self.node_map = self._create_node_map()
        self.state_map = self._create_state_map()
        
    def _extract_nodes(self) -> List[str]:
        """Extract all unique nodes from components."""
        nodes = set()
        for comp in self.components:
            nodes.update(comp.nodes)
        return sorted(list(nodes))
    
    def _extract_state_variables(self) -> List[str]:
        """Extract all state variables from components."""
        state_vars = []
        for comp in self.components:
            if isinstance(comp, type(next(c for c in self.components 
                                        if hasattr(c, 'state_variables')))):
                for state_name in comp.state_variables:
                    state_vars.append(f"{comp.name}_{state_name}")
        return state_vars
    
    def _create_node_map(self) -> Dict[str, int]:
        """Create mapping from node names to matrix indices."""
        # Remove ground node (assumed to be '0' or 'gnd')
        non_ground_nodes = [n for n in self.nodes if n not in ['0', 'gnd', 'GND']]
        return {node: i for i, node in enumerate(non_ground_nodes)}
    
    def _create_state_map(self) -> Dict[str, int]:
        """Create mapping from state variable names to indices."""
        return {state: i for i, state in enumerate(self.state_variables)}
    
    def get_system_matrices(self, t: float, control_input: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Generate system matrices for state-space representation.
        
        Args:
            t: Current time
            control_input: Control input vector
            
        Returns:
            A, B, C matrices for the system
        """
        n_nodes = len(self.node_map)
        n_states = len(self.state_variables)
        
        # Initialize matrices
        G_total = np.zeros((n_nodes, n_nodes))
        C_total = np.zeros((n_nodes, n_nodes))
        B_total = np.zeros((n_nodes, n_states))
        L_total = np.zeros((n_states, n_nodes))
        
        # Assemble matrices from component stamps
        for comp in self.components:
            stamps = comp.get_stamps(self.node_map, self.state_map)
            
            if stamps['G'] is not None:
                G_total += stamps['G']
            if stamps['C'] is not None:
                C_total += stamps['C']
            if stamps['B'] is not None:
                B_total += stamps['B']
            if stamps['L'] is not None:
                L_total += stamps['L']
        
        # Form state-space matrices
        # For now, simplified approach - full MNA would be more complex
        A = np.zeros((n_states, n_states))
        B = np.zeros((n_states, 1))  # Single control input for now
        
        # Simplified state-space formulation
        # This needs to be customized based on circuit topology
        return A, B, np.eye(n_states)
    
    def get_state_space_equations(self, t: float, x: np.ndarray, u: np.ndarray) -> np.ndarray:
        """
        Generate state-space equations dx/dt = f(x, u, t).
        
        Args:
            t: Current time
            x: State vector
            u: Control input vector
            
        Returns:
            Derivative of state vector
        """
        # Buck converter example equations
        # This is a simplified version - real implementation would use MNA
        
        # Extract parameters from components
        L_value = None
        C_value = None
        R_value = None
        V_in = None
        
        for comp in self.components:
            if hasattr(comp, 'params'):
                if 'L' in comp.params:
                    L_value = comp.params['L']
                elif 'C' in comp.params:
                    C_value = comp.params['C']
                elif 'R' in comp.params:
                    R_value = comp.params['R']
                elif hasattr(comp, 'get_voltage'):
                    V_in = comp.get_voltage(t)
        
        if L_value is None or C_value is None or R_value is None or V_in is None:
            return np.zeros_like(x)
        
        # Buck converter state equations
        # x = [i_L, v_C]
        i_L = x[0]
        v_C = x[1]
        duty_cycle = u[0] if len(u) > 0 else 0.5
        
        di_L_dt = (V_in * duty_cycle - v_C) / L_value
        dv_C_dt = (i_L - v_C / R_value) / C_value
        
        return np.array([di_L_dt, dv_C_dt])
    
    def simulate(self, t_span: Tuple[float, float], x0: np.ndarray, 
                control_func) -> Dict[str, Any]:
        """
        Simulate the circuit over a time span.
        
        Args:
            t_span: Time span (t0, tf)
            x0: Initial state vector
            control_func: Function that returns control input at time t
            
        Returns:
            Dictionary with simulation results
        """
        def state_derivative(t, x):
            u = control_func(t)
            return self.get_state_space_equations(t, x, u)
        
        # Solve ODE
        sol = solve_ivp(
            state_derivative,
            t_span,
            x0,
            method='RK45',
            rtol=1e-6,
            atol=1e-9,
            dense_output=True
        )
        
        return {
            't': sol.t,
            'x': sol.y,
            'sol': sol
        }
    
    def get_observation_space_size(self) -> int:
        """Get the size of the observation space."""
        return len(self.state_variables)
    
    def get_action_space_size(self) -> int:
        """Get the size of the action space."""
        return 1  # Single control input (duty cycle) for now
    
    def reset(self) -> np.ndarray:
        """Reset circuit to initial state."""
        # Return initial state vector based on component initial conditions
        x0 = []
        for comp in self.components:
            if hasattr(comp, 'state_variables'):
                for var_name, value in comp.state_variables.items():
                    x0.append(value)
        
        return np.array(x0) if x0 else np.array([0.0, 0.0])
    
    def get_observation(self, state: np.ndarray) -> np.ndarray:
        """Get observation from current state."""
        return state.copy()
    
    def get_reward(self, state: np.ndarray, action: np.ndarray, 
                  reference_voltage: float = 5.0) -> float:
        """
        Calculate reward based on performance metrics.
        
        Args:
            state: Current state vector
            action: Current action vector
            reference_voltage: Target output voltage
            
        Returns:
            Reward value
        """
        # Extract output voltage (assuming it's the capacitor voltage)
        if len(state) >= 2:
            v_out = state[1]  # Second state variable is capacitor voltage
        else:
            v_out = 0.0
        
        # Reward based on voltage regulation
        voltage_error = abs(v_out - reference_voltage)
        reward = -voltage_error - 0.1 * np.sum(np.abs(action))
        
        return reward
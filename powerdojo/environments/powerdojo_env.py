"""
PowerDojo Environment - Gymnasium-compatible environment for power electronics simulation.
"""

import numpy as np
import gymnasium as gym
from gymnasium import spaces
from typing import Dict, Any, Optional, Tuple
import logging

from ..circuits.circuit import Circuit


class PowerDojoEnv(gym.Env):
    """
    The main environment class that AI agents will interact with.
    
    This environment provides a gymnasium-compatible interface for power electronics
    simulation, allowing AI agents to learn control strategies for various converter
    topologies.
    """
    
    metadata = {"render_modes": ["human", "rgb_array"], "render_fps": 30}
    
    def __init__(self, circuit: Circuit, sim_config: Dict[str, Any],
                 render_mode: Optional[str] = None):
        """
        Initialize PowerDojo environment.
        
        Args:
            circuit: Circuit instance to simulate
            sim_config: Simulation configuration dictionary
            render_mode: Rendering mode for visualization
        """
        super().__init__()
        
        self.circuit = circuit
        self.sim_config = sim_config
        self.render_mode = render_mode
        
        # Simulation parameters
        self.t_start = sim_config.get('t_start', 0.0)
        self.t_end = sim_config.get('t_end', 0.1)
        self.dt = sim_config.get('dt', 1e-4)
        self.reference_voltage = sim_config.get('reference_voltage', 5.0)
        self.max_current = sim_config.get('max_current', 10.0)
        self.max_voltage = sim_config.get('max_voltage', 50.0)
        
        # State tracking
        self.current_time = self.t_start
        self.state = None
        self.history = {
            'time': [],
            'states': [],
            'actions': [],
            'rewards': []
        }
        
        # Define spaces
        obs_size = circuit.get_observation_space_size()
        self.observation_space = spaces.Box(
            low=-np.inf,
            high=np.inf,
            shape=(obs_size,),
            dtype=np.float32
        )
        
        # Action space: duty cycle [0, 1]
        self.action_space = spaces.Box(
            low=0.0,
            high=1.0,
            shape=(1,),
            dtype=np.float32
        )
        
        # Logging
        self.logger = logging.getLogger(__name__)
        
    def _get_observation(self) -> np.ndarray:
        """Get current observation from circuit."""
        return self.circuit.get_observation(self.state)
    
    def _get_reward(self, action: np.ndarray) -> float:
        """Calculate reward based on current state and action."""
        return self.circuit.get_reward(self.state, action, self.reference_voltage)
    
    def _get_terminated(self) -> bool:
        """Check if episode should terminate."""
        # Terminate if current or voltage exceeds limits
        if len(self.state) >= 1:
            i_L = abs(self.state[0])
            if i_L > self.max_current:
                return True
        
        if len(self.state) >= 2:
            v_C = abs(self.state[1])
            if v_C > self.max_voltage:
                return True
        
        return False
    
    def _get_truncated(self) -> bool:
        """Check if episode should be truncated."""
        return self.current_time >= self.t_end
    
    def _get_info(self) -> Dict[str, Any]:
        """Get additional information."""
        return {
            'time': self.current_time,
            'reference_voltage': self.reference_voltage,
            'circuit': self.circuit.__class__.__name__
        }
    
    def reset(self, seed: Optional[int] = None, options: Optional[Dict] = None) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Reset the environment to initial state.
        
        Args:
            seed: Random seed for reproducibility
            options: Additional reset options
            
        Returns:
            Tuple of (observation, info)
        """
        super().reset(seed=seed)
        
        # Reset circuit
        self.state = self.circuit.reset()
        self.current_time = self.t_start
        
        # Clear history
        self.history = {
            'time': [self.current_time],
            'states': [self.state.copy()],
            'actions': [np.array([0.5])],
            'rewards': [0.0]
        }
        
        observation = self._get_observation()
        info = self._get_info()
        
        return observation, info
    
    def step(self, action: np.ndarray) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
        """
        Execute one step in the environment.
        
        Args:
            action: Control action (duty cycle)
            
        Returns:
            Tuple of (observation, reward, terminated, truncated, info)
        """
        # Clip action to valid range
        action = np.clip(action, self.action_space.low, self.action_space.high)
        
        # Create control function for simulation
        def control_func(t):
            return action
        
        # Simulate one step
        t_span = (self.current_time, self.current_time + self.dt)
        result = self.circuit.simulate(t_span, self.state, control_func)
        
        # Update state and time
        if len(result['t']) > 0:
            self.state = result['x'][:, -1]
            self.current_time = result['t'][-1]
        
        # Calculate reward
        reward = self._get_reward(action)
        
        # Check termination conditions
        terminated = self._get_terminated()
        truncated = self._get_truncated()
        
        # Update history
        self.history['time'].append(self.current_time)
        self.history['states'].append(self.state.copy())
        self.history['actions'].append(action.copy())
        self.history['rewards'].append(reward)
        
        # Get observation and info
        observation = self._get_observation()
        info = self._get_info()
        
        return observation, reward, terminated, truncated, info
    
    def render(self) -> Optional[np.ndarray]:
        """
        Render the environment.
        
        Returns:
            Rendered frame if render_mode is 'rgb_array', None otherwise
        """
        if self.render_mode == "human":
            # Simple text-based rendering
            print(f"Time: {self.current_time:.4f}s")
            if len(self.state) >= 2:
                print(f"Inductor Current: {self.state[0]:.2f}A")
                print(f"Capacitor Voltage: {self.state[1]:.2f}V")
            print("-" * 40)
        
        elif self.render_mode == "rgb_array":
            # Placeholder for matplotlib rendering
            return np.zeros((480, 640, 3), dtype=np.uint8)
        
        return None
    
    def close(self) -> None:
        """Close the environment and cleanup resources."""
        pass
    
    def get_history(self) -> Dict[str, Any]:
        """Get simulation history."""
        return self.history.copy()
    
    def plot_history(self) -> None:
        """Plot simulation history using matplotlib."""
        try:
            import matplotlib.pyplot as plt
            
            fig, axes = plt.subplots(3, 1, figsize=(10, 8))
            
            # Plot states
            time = np.array(self.history['time'])
            states = np.array(self.history['states'])
            actions = np.array(self.history['actions'])
            rewards = np.array(self.history['rewards'])
            
            if len(states.shape) == 2 and states.shape[1] >= 2:
                axes[0].plot(time, states[:, 0], label='Inductor Current')
                axes[0].set_ylabel('Current (A)')
                axes[0].legend()
                
                axes[1].plot(time, states[:, 1], label='Capacitor Voltage', color='orange')
                axes[1].axhline(y=self.reference_voltage, color='r', linestyle='--', label='Reference')
                axes[1].set_ylabel('Voltage (V)')
                axes[1].legend()
            
            axes[2].plot(time, actions, label='Duty Cycle', color='green')
            axes[2].set_ylabel('Duty Cycle')
            axes[2].set_xlabel('Time (s)')
            axes[2].legend()
            
            plt.tight_layout()
            plt.show()
            
        except ImportError:
            self.logger.warning("matplotlib not available for plotting")
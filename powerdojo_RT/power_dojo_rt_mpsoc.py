import gymnasium as gym
from gymnasium import spaces
import numpy as np
import ctypes
import os
import sys
from typing import Dict, Tuple, Any, Optional

# Load the C shared library
def load_powerdojo_library():
    """Load the PowerDojo C library."""
    possible_paths = [
        "./libpowerdojo.so",
        "./libpowerdojo.dylib",
        "./powerdojo.dll",
        "../libpowerdojo.so",
        "../libpowerdojo.dylib"
    ]
    
    for path in possible_paths:
        if os.path.exists(path):
            try:
                return ctypes.CDLL(path)
            except OSError as e:
                print(f"Warning: Failed to load library at {path}: {e}")
                continue
    
    # If no library found, try system library
    try:
        return ctypes.CDLL("libpowerdojo.so")
    except OSError:
        pass
    
    raise RuntimeError("PowerDojo library not found. Please build the library first.")

# Load the library
try:
    lib = load_powerdojo_library()
except RuntimeError as e:
    print(f"Warning: {e}")
    print("Using simulated hardware instead...")
    lib = None

# Define function prototypes
if lib:
    lib.initialize_accelerator.restype = ctypes.c_void_p
    lib.initialize_accelerator.argtypes = []
    
    lib.execute_step.argtypes = [
        ctypes.c_void_p,      # hardware handle
        ctypes.c_float,       # duty_cycle
        ctypes.c_float,       # vin
        ctypes.POINTER(ctypes.c_float),  # il_out
        ctypes.POINTER(ctypes.c_float)   # vc_out
    ]
    lib.execute_step.restype = ctypes.c_int
    
    lib.reset_simulation.argtypes = [ctypes.c_void_p]
    lib.reset_simulation.restype = ctypes.c_int
    
    lib.cleanup.argtypes = [ctypes.c_void_p]
    lib.cleanup.restype = None

class PowerDojoRTEnv(gym.Env):
    """
    PowerDojo-RT environment for MPSoC with VHDL accelerator.
    
    This environment provides a gymnasium interface to control a power electronics
    simulation running on hardware (FPGA) via a C library interface.
    """
    
    metadata = {
        "render_modes": ["human", "rgb_array"],
        "render_fps": 30
    }
    
    def __init__(self, circuit_config: Optional[Dict[str, Any]] = None, use_hardware: bool = True):
        """
        Initialize the PowerDojo-RT environment.
        
        Args:
            circuit_config: Configuration dictionary for the circuit parameters
            use_hardware: Whether to use actual hardware or simulation fallback
        """
        super().__init__()
        
        print("Initializing PowerDojo-RT MPSoC environment...")
        
        # Default configuration
        self.config = {
            "vin": 12.0,           # Input voltage (V)
            "l": 22e-6,           # Inductance (H)
            "c": 470e-6,          # Capacitance (F)
            "r_load": 4.0,        # Load resistance (Ω)
            "dt": 1e-7,           # Time step (s)
            "max_voltage": 15.0,  # Maximum allowed voltage
            "max_current": 5.0,   # Maximum allowed current
            "target_voltage": 5.0, # Target output voltage
            "reward_weights": {
                "voltage_error": 1.0,
                "current_penalty": 0.1,
                "efficiency": 0.01
            }
        }
        
        # Override with user config
        if circuit_config:
            self.config.update(circuit_config)
        
        # Action space: duty cycle [0, 1]
        self.action_space = spaces.Box(
            low=0.0, high=1.0, shape=(1,), dtype=np.float64
        )
        
        # Observation space: [inductor_current, capacitor_voltage]
        self.observation_space = spaces.Box(
            low=np.array([-self.config["max_current"], 0.0]),
            high=np.array([self.config["max_current"], self.config["max_voltage"]]),
            dtype=np.float64
        )
        
        # Initialize hardware connection
        self.use_hardware = use_hardware and lib is not None
        self.hw_ptr = None
        self.state = np.array([0.0, 0.0])  # [i_L, v_C]
        
        if self.use_hardware:
            try:
                self.hw_ptr = lib.initialize_accelerator()
                if not self.hw_ptr:
                    print("Warning: Failed to initialize hardware, using simulation fallback")
                    self.use_hardware = False
                else:
                    print("Hardware accelerator initialized successfully")
            except Exception as e:
                print(f"Warning: Hardware initialization failed: {e}, using simulation fallback")
                self.use_hardware = False
        else:
            print("Using software simulation mode")
        
        # Simulation variables for software fallback
        self.sim_il = 0.0
        self.sim_vc = 0.0
        
    def reset(self, seed=None, options=None) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Reset the environment to initial state.
        
        Returns:
            observation: Initial state [i_L, v_C]
            info: Additional information dictionary
        """
        super().reset(seed=seed)
        
        # Reset state
        self.state = np.array([0.0, 0.0])
        
        # Reset hardware if available
        if self.use_hardware and self.hw_ptr:
            lib.reset_simulation(self.hw_ptr)
        else:
            # Reset software simulation
            self.sim_il = 0.0
            self.sim_vc = 0.0
        
        return self.state, {"hardware_mode": self.use_hardware}
    
    def _hardware_step(self, duty_cycle: float) -> np.ndarray:
        """Execute one step using hardware accelerator."""
        il_out = ctypes.c_float()
        vc_out = ctypes.c_float()
        
        # Execute step on hardware
        result = lib.execute_step(
            self.hw_ptr,
            duty_cycle,
            self.config["vin"],
            ctypes.byref(il_out),
            ctypes.byref(vc_out)
        )
        
        if result != 0:
            raise RuntimeError("Hardware simulation step failed")
        
        return np.array([il_out.value, vc_out.value])
    
    def _software_step(self, duty_cycle: float) -> np.ndarray:
        """Execute one step using software simulation."""
        # Extract parameters
        vin = self.config["vin"]
        L = self.config["l"]
        C = self.config["c"]
        R_load = self.config["r_load"]
        dt = self.config["dt"]
        
        # Power electronics equations
        di_L = (vin * duty_cycle - self.sim_vc) / L
        dv_C = (self.sim_il - self.sim_vc / R_load) / C
        
        # Update state
        self.sim_il += di_L * dt
        self.sim_vc += dv_C * dt
        
        return np.array([self.sim_il, self.sim_vc])
    
    def step(self, action: np.ndarray) -> Tuple[np.ndarray, float, bool, bool, Dict[str, Any]]:
        """
        Execute one step of the environment.
        
        Args:
            action: Duty cycle [0, 1]
            
        Returns:
            observation: New state [i_L, v_C]
            reward: Reward value
            terminated: Whether episode is terminated
            truncated: Whether episode was truncated
            info: Additional information
        """
        duty_cycle = float(np.clip(action[0], 0.0, 1.0))
        
        # Execute simulation step
        if self.use_hardware and self.hw_ptr:
            self.state = self._hardware_step(duty_cycle)
        else:
            self.state = self._software_step(duty_cycle)
        
        # Calculate reward
        reward = self._calculate_reward()
        
        # Check termination conditions
        terminated = self._check_termination()
        truncated = False
        
        info = {
            "duty_cycle": duty_cycle,
            "vin": self.config["vin"],
            "hardware_mode": self.use_hardware
        }
        
        return self.state, reward, terminated, truncated, info
    
    def _calculate_reward(self) -> float:
        """Calculate the reward based on current state."""
        il, vc = self.state
        target = self.config["target_voltage"]
        
        # Voltage error reward (negative MSE)
        voltage_error = abs(vc - target)
        voltage_reward = -voltage_error * self.config["reward_weights"]["voltage_error"]
        
        # Current penalty (minimize unnecessary current)
        current_penalty = abs(il) * self.config["reward_weights"]["current_penalty"]
        
        # Efficiency reward (maximize useful power)
        if abs(il) > 0.01:
            efficiency_reward = (vc * il) * self.config["reward_weights"]["efficiency"]
        else:
            efficiency_reward = 0.0
        
        return voltage_reward - current_penalty + efficiency_reward
    
    def _check_termination(self) -> bool:
        """Check if episode should be terminated."""
        il, vc = self.state
        
        # Terminate if values exceed safe limits
        if abs(il) > self.config["max_current"]:
            return True
        if vc < 0 or vc > self.config["max_voltage"]:
            return True
        
        return False
    
    def render(self, mode="human"):
        """Render the current state."""
        if mode == "human":
            il, vc = self.state
            print(f"State: i_L={il:.4f}A, v_C={vc:.4f}V")
        elif mode == "rgb_array":
            # Return a simple visualization as RGB array
            import matplotlib.pyplot as plt
            import matplotlib.patches as patches
            
            fig, ax = plt.subplots(1, 1, figsize=(8, 6))
            
            # Create a simple circuit diagram
            ax.set_xlim(0, 10)
            ax.set_ylim(0, 10)
            ax.set_aspect('equal')
            
            # Add components
            ax.text(2, 5, f"Vin={self.config['vin']}V", ha='center', va='center', 
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightblue"))
            ax.text(5, 5, f"L={self.config['l']*1e6:.0f}µH", ha='center', va='center',
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgreen"))
            ax.text(8, 5, f"C={self.config['c']*1e6:.0f}µF", ha='center', va='center',
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightyellow"))
            
            # Add current readings
            ax.text(3, 2, f"i_L={self.state[0]:.3f}A", ha='center', va='center',
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightcoral"))
            ax.text(7, 2, f"v_C={self.state[1]:.3f}V", ha='center', va='center',
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightcoral"))
            
            ax.set_title("PowerDojo-RT Circuit State")
            ax.axis('off')
            
            # Convert to RGB array
            fig.canvas.draw()
            buf = fig.canvas.tostring_rgb()
            ncols, nrows = fig.canvas.get_width_height()
            rgb_array = np.frombuffer(buf, dtype=np.uint8).reshape(nrows, ncols, 3)
            
            plt.close(fig)
            return rgb_array
    
    def close(self):
        """Clean up resources."""
        if self.hw_ptr and lib:
            lib.cleanup(self.hw_ptr)
            self.hw_ptr = None
        print("PowerDojo-RT environment closed")
    
    def get_config(self) -> Dict[str, Any]:
        """Get current configuration."""
        return self.config.copy()
    
    def set_input_voltage(self, vin: float):
        """Set input voltage (only affects software simulation)."""
        self.config["vin"] = vin

# Example usage
if __name__ == "__main__":
    import time
    
    # Create environment
    config = {
        "vin": 12.0,
        "target_voltage": 5.0,
        "max_voltage": 15.0,
        "max_current": 5.0
    }
    
    env = PowerDojoRTEnv(circuit_config=config, use_hardware=True)
    
    # Test environment
    obs, info = env.reset()
    print(f"Initial state: {obs}")
    print(f"Hardware mode: {info['hardware_mode']}")
    
    # Run some steps
    for step in range(10):
        action = np.array([0.4 + 0.1 * np.sin(step * 0.5)])
        obs, reward, terminated, truncated, info = env.step(action)
        
        print(f"Step {step}: action={action[0]:.3f}, "
              f"state={obs}, reward={reward:.3f}")
        
        if terminated:
            print("Episode terminated")
            break
    
    env.close()
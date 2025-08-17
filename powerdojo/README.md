# PowerDojo: A Simulation Environment for Power Electronics

PowerDojo is a high-fidelity simulation environment for power electronics systems, designed specifically for AI training and testing. It provides a gymnasium-compatible interface that enables seamless integration with reinforcement learning algorithms.

## Features

- **High-Fidelity Simulation**: Circuit-level modeling with detailed nonlinear phenomena
- **AI-Friendly API**: Fully compatible with gymnasium (formerly OpenAI Gym)
- **Flexible Topologies**: Support for arbitrary converter designs
- **Reproducible Results**: Deterministic simulation for reliable benchmarking
- **Modular Design**: Easy to extend with new components and topologies

## Quick Start

### Installation

```bash
# Install from source
git clone https://github.com/WattAgent/PowerDojo.git
cd PowerDojo
pip install -e .

# Or install with visualization support
pip install -e ".[visualization]"
```

### Basic Usage

```python
import numpy as np
from powerdojo.examples.buck_converter import create_buck_env

# Create Buck converter environment
env = create_buck_env()

# Reset environment
observation, info = env.reset()

# Run simulation with simple control
for step in range(100):
    # Fixed duty cycle control
    action = np.array([0.42])  # 42% duty cycle
    observation, reward, terminated, truncated, info = env.step(action)
    
    if terminated or truncated:
        break

# Visualize results
env.plot_history()
```

### Custom Circuit

```python
from powerdojo.components.base import Resistor, Inductor, Capacitor, VoltageSource
from powerdojo.circuits.circuit import Circuit
from powerdojo.environments.powerdojo_env import PowerDojoEnv

# Create components
components = [
    VoltageSource('Vin', ['vin', 'gnd'], lambda t: 12.0),
    Inductor('L1', ['vin', 'vout'], 100e-6, initial_current=0.0),
    Capacitor('C1', ['vout', 'gnd'], 100e-6, initial_voltage=0.0),
    Resistor('R1', ['vout', 'gnd'], 10.0)
]

# Create circuit and environment
circuit = Circuit(components)
config = {
    't_start': 0.0,
    't_end': 0.01,
    'dt': 1e-4,
    'reference_voltage': 5.0
}

env = PowerDojoEnv(circuit, config)
```

## Architecture

### Core Components

- **PowerElectronicComponent**: Base class for all circuit components
- **Circuit**: Manages component connections and generates state-space equations
- **PowerDojoEnv**: Gymnasium-compatible environment for AI training

### Supported Components

- Resistors
- Inductors (with initial current)
- Capacitors (with initial voltage)
- Voltage sources (time-varying)
- Ideal MOSFET switches

### Example Circuits

- Buck converter
- Boost converter
- Buck-boost converter
- SEPIC converter

## API Reference

### PowerDojoEnv

The main environment class with standard gymnasium interface:

```python
class PowerDojoEnv(gym.Env):
    def __init__(self, circuit: Circuit, sim_config: Dict[str, Any])
    def reset(self) -> Tuple[Observation, Info]
    def step(self, action: np.ndarray) -> Tuple[Observation, float, bool, bool, Info]
```

### Circuit

```python
class Circuit:
    def __init__(self, components: List[PowerElectronicComponent])
    def simulate(self, t_span, x0, control_func) -> Dict[str, Any]
    def get_reward(self, state, action, reference_voltage) -> float
```

## Development

### Running Tests

```bash
pip install -e ".[dev]"
pytest tests/
```

### Code Formatting

```bash
black powerdojo/
flake8 powerdojo/
mypy powerdojo/
```

## Examples

### Buck Converter Control

```python
from powerdojo.examples.buck_converter import test_buck_converter, interactive_control_demo

# Run basic test
test_buck_converter()

# Run interactive demo
interactive_control_demo()
```

### Custom RL Training

```python
import gymnasium as gym
from stable_baselines3 import PPO
from powerdojo.examples.buck_converter import create_buck_env

# Create environment
env = create_buck_env()

# Train agent
model = PPO("MlpPolicy", env, verbose=1)
model.learn(total_timesteps=10000)

# Test trained agent
obs, _ = env.reset()
for _ in range(100):
    action, _ = model.predict(obs)
    obs, reward, terminated, truncated, info = env.step(action)
    if terminated or truncated:
        break

env.plot_history()
```

## Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Citation

If you use PowerDojo in your research, please cite:

```bibtex
@software{powerdojo2024,
  title={PowerDojo: A Simulation Environment for Power Electronics},
  author={WattAgent Team},
  year={2024},
  url={https://github.com/WattAgent/PowerDojo}
}
```
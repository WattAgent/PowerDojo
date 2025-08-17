"""
Simple demonstration of PowerDojo usage.
"""

import numpy as np
from powerdojo.examples.buck_converter import create_buck_env
from powerdojo.components.base import Resistor, Inductor, Capacitor, VoltageSource
from powerdojo.circuits.circuit import Circuit
from powerdojo.environments.powerdojo_env import PowerDojoEnv


def simple_usage_example():
    """Simple usage example without creating full circuit."""
    print("PowerDojo Simple Usage Example")
    print("=" * 40)
    
    # Create components for a simple Buck converter
    components = [
        VoltageSource('Vin', ['vin', 'gnd'], lambda t: 12.0),
        Inductor('L1', ['vin', 'vout'], 100e-6, initial_current=0.0),
        Capacitor('C1', ['vout', 'gnd'], 100e-6, initial_voltage=0.0),
        Resistor('R1', ['vout', 'gnd'], 10.0)
    ]
    
    # Create circuit
    circuit = Circuit(components)
    
    # Create environment
    config = {
        't_start': 0.0,
        't_end': 0.005,      # 5 ms
        'dt': 1e-4,          # 100 μs
        'reference_voltage': 5.0,
        'max_current': 3.0,
        'max_voltage': 15.0
    }
    
    env = PowerDojoEnv(circuit, config)
    
    # Test random agent
    obs, info = env.reset()
    print(f"Environment reset. Initial state: {obs}")
    
    total_reward = 0
    for step in range(50):
        # Random action between 0 and 1
        action = np.random.uniform(0, 1, size=(1,))
        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += reward
        
        if step % 10 == 0:
            print(f"Step {step:2d}: Action={action[0]:.3f}, "
                  f"State=[{obs[0]:.2f}, {obs[1]:.2f}], "
                  f"Reward={reward:.3f}")
        
        if terminated or truncated:
            break
    
    print(f"\nEpisode finished after {step + 1} steps")
    print(f"Total reward: {total_reward:.2f}")
    print(f"Final state: [{obs[0]:.2f}, {obs[1]:.2f}]")
    
    return env


def constant_control_example():
    """Example with constant control input."""
    print("\nConstant Control Example")
    print("=" * 25)
    
    env = create_buck_env()
    obs, info = env.reset()
    
    # Use constant duty cycle
    duty_cycle = 0.42  # 5V from 12V input
    
    print(f"Target output: 5.0V")
    print(f"Input voltage: 12.0V")
    print(f"Using duty cycle: {duty_cycle}")
    
    for step in range(100):
        action = np.array([duty_cycle])
        obs, reward, terminated, truncated, info = env.step(action)
        
        if step % 20 == 0:
            print(f"Time: {step * 0.1:.1f}ms, "
                  f"Output: {obs[1]:.2f}V, "
                  f"Current: {obs[0]:.2f}A")
        
        if terminated:
            print("Episode terminated due to constraint violation")
            break
    
    final_voltage = obs[1] if len(obs) >= 2 else 0
    error = abs(final_voltage - 5.0)
    print(f"\nFinal output voltage: {final_voltage:.2f}V")
    print(f"Regulation error: {error:.2f}V")


if __name__ == "__main__":
    # Run examples
    env1 = simple_usage_example()
    constant_control_example()
    
    print("\nDemo completed!")
    print("You can now use PowerDojo for your power electronics simulations.")
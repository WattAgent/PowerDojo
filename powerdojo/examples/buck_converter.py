"""
Example implementation of a Buck converter circuit in PowerDojo.
"""

import numpy as np
from typing import Dict, Any
import matplotlib.pyplot as plt

from ..components.base import Resistor, Inductor, Capacitor, VoltageSource, IdealMOSFET
from ..circuits.circuit import Circuit
from ..environments.powerdojo_env import PowerDojoEnv


def create_buck_converter() -> Circuit:
    """
    Create a standard Buck converter circuit.
    
    Returns:
        Circuit: Buck converter circuit
    """
    # Component parameters
    V_in = 12.0  # Input voltage (V)
    L = 100e-6   # Inductance (100 μH)
    C = 100e-6   # Capacitance (100 μF)
    R = 10.0     # Load resistance (10 Ω)
    R_on = 0.01  # MOSFET on-resistance (10 mΩ)
    
    # Create components
    components = [
        # Input voltage source
        VoltageSource('Vin', ['vin', 'gnd'], lambda t: V_in),
        
        # MOSFET switch
        IdealMOSFET('Q1', ['vin', 'sw', 'gate'], R_on),
        
        # Inductor
        Inductor('L1', ['sw', 'vout'], L, initial_current=0.0),
        
        # Output capacitor
        Capacitor('C1', ['vout', 'gnd'], C, initial_voltage=0.0),
        
        # Load resistor
        Resistor('R1', ['vout', 'gnd'], R)
    ]
    
    return Circuit(components)


def create_buck_env() -> PowerDojoEnv:
    """
    Create a PowerDojo environment for Buck converter control.
    
    Returns:
        PowerDojoEnv: Configured environment
    """
    circuit = create_buck_converter()
    
    config = {
        't_start': 0.0,
        't_end': 0.01,      # 10 ms simulation
        'dt': 1e-4,         # 100 μs step
        'reference_voltage': 5.0,  # Target 5V output
        'max_current': 5.0,        # Max inductor current
        'max_voltage': 20.0        # Max capacitor voltage
    }
    
    return PowerDojoEnv(circuit, config)


def test_buck_converter():
    """Test the Buck converter with simple control."""
    print("Testing Buck converter...")
    
    # Create environment
    env = create_buck_env()
    
    # Reset environment
    obs, info = env.reset()
    print(f"Initial observation: {obs}")
    
    # Simple control test - fixed duty cycle
    duty_cycle = 0.42  # For 12V -> 5V, ideal duty = 5/12 ≈ 0.42
    
    # Run simulation
    total_reward = 0
    steps = 0
    
    for _ in range(100):
        action = np.array([duty_cycle])
        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += reward
        steps += 1
        
        if terminated or truncated:
            break
    
    print(f"Simulation completed in {steps} steps")
    print(f"Total reward: {total_reward:.2f}")
    print(f"Final observation: {obs}")
    
    # Plot results
    try:
        env.plot_history()
    except ImportError:
        print("matplotlib not available - skipping plots")


def interactive_control_demo():
    """Interactive demo with varying duty cycle."""
    print("\nInteractive Buck converter demo")
    print("Testing different duty cycles...")
    
    env = create_buck_env()
    
    duty_cycles = [0.2, 0.4, 0.6, 0.8]
    results = []
    
    for duty in duty_cycles:
        obs, info = env.reset()
        
        # Run for 5ms with fixed duty cycle
        for _ in range(50):
            action = np.array([duty])
            obs, reward, terminated, truncated, info = env.step(action)
            
            if terminated:
                break
        
        # Record final values
        if len(obs) >= 2:
            final_voltage = obs[1]  # Capacitor voltage
            results.append((duty, final_voltage))
    
    print("\nDuty Cycle vs Output Voltage:")
    print("Duty Cycle | Output Voltage")
    print("-" * 25)
    for duty, voltage in results:
        print(f"{duty:8.2f} | {voltage:12.2f}V")


if __name__ == "__main__":
    # Run tests
    test_buck_converter()
    interactive_control_demo()
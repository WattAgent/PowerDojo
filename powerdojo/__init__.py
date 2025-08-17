"""
PowerDojo: A Simulation Environment for Power Electronics

This package provides a robust and AI-friendly environment for designing,
training, and testing power electronics systems.
"""

__version__ = "0.1.0"
__author__ = "WattAgent Team"

from .environments.powerdojo_env import PowerDojoEnv
from .components.base import PowerElectronicComponent
from .circuits.circuit import Circuit

__all__ = [
    "PowerDojoEnv",
    "PowerElectronicComponent", 
    "Circuit"
]
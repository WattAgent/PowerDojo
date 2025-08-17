"""
Setup script for PowerDojo.
"""

from setuptools import setup, find_packages
import os

# Read the contents of README file
this_directory = os.path.abspath(os.path.dirname(__file__))
try:
    with open(os.path.join(this_directory, 'README.md'), encoding='utf-8') as f:
        long_description = f.read()
except FileNotFoundError:
    long_description = "PowerDojo: A Simulation Environment for Power Electronics"

setup(
    name="powerdojo",
    version="0.1.0",
    author="WattAgent Team",
    author_email="team@wattagent.ai",
    description="A high-fidelity simulation environment for power electronics",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/WattAgent/PowerDojo",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Science/Research",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Scientific/Engineering :: Electronic Design Automation (EDA)",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    python_requires=">=3.8",
    install_requires=[
        "numpy>=1.21.0",
        "scipy>=1.7.0",
        "gymnasium>=0.28.0",
    ],
    extras_require={
        "visualization": ["matplotlib>=3.5.0"],
        "dev": [
            "pytest>=7.0.0",
            "pytest-cov>=4.0.0",
            "black>=22.0.0",
            "flake8>=4.0.0",
            "mypy>=0.991",
        ],
        "docs": [
            "sphinx>=5.0.0",
            "sphinx-rtd-theme>=1.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "powerdojo-demo=powerdojo.examples.simple_demo:main",
            "powerdojo-buck=powerdojo.examples.buck_converter:main",
        ],
    },
)
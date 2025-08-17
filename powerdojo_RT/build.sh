#!/bin/bash

# PowerDojo-RT Build Script
# This script builds the complete PowerDojo-RT system

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}PowerDojo-RT Build System${NC}"
echo "=========================="

# Check if we're on Linux
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    echo "Building for Linux..."
    LIB_EXT="so"
elif [[ "$OSTYPE" == "darwin"* ]]; then
    echo "Building for macOS..."
    LIB_EXT="dylib"
else
    echo -e "${RED}Unsupported OS: $OSTYPE${NC}"
    exit 1
fi

# Check dependencies
echo "Checking dependencies..."
if ! command -v gcc &> /dev/null; then
    echo -e "${RED}gcc not found. Please install gcc.${NC}"
    exit 1
fi

if ! command -v python3 &> /dev/null; then
    echo -e "${RED}python3 not found. Please install python3.${NC}"
    exit 1
fi

# Build the C library
echo -e "${YELLOW}Building C library...${NC}"
gcc -Wall -Wextra -std=c99 -O2 -fPIC -c host_controller.c -o host_controller.o
gcc -shared -o libpowerdojo.${LIB_EXT} host_controller.o -lm

echo -e "${GREEN}Library built: libpowerdojo.${LIB_EXT}${NC}"

# Build test executable
echo -e "${YELLOW}Building test executable...${NC}"
gcc -DSTANDALONE_TEST -o powerdojo_test host_controller.c -lm

echo -e "${GREEN}Test executable built: powerdojo_test${NC}"

# Create header file
echo -e "${YELLOW}Creating header file...${NC}"
cat > powerdojo.h << EOF
#ifndef POWERDOJO_H
#define POWERDOJO_H

#include <stdint.h>

typedef struct PowerDojoHardware PowerDojoHardware;

// Initialize hardware accelerator
PowerDojoHardware* initialize_accelerator();

// Execute one simulation step
int execute_step(PowerDojoHardware* hw, float duty_cycle_in, float vin_in, 
                 float* il_out, float* vc_out);

// Reset simulation state
int reset_simulation(PowerDojoHardware* hw);

// Clean up hardware resources
void cleanup(PowerDojoHardware* hw);

// Test hardware functionality
int test_hardware(PowerDojoHardware* hw);

#endif // POWERDOJO_H
EOF

echo -e "${GREEN}Header file created: powerdojo.h${NC}"

# Install Python dependencies
echo -e "${YELLOW}Installing Python dependencies...${NC}"
if [ -f requirements.txt ]; then
    python3 -m pip install -r requirements.txt
else
    echo "requirements.txt not found, installing basic dependencies..."
    python3 -m pip install gymnasium numpy matplotlib
fi

# Test Python module
echo -e "${YELLOW}Testing Python module...${NC}"
python3 -c "
import sys
try:
    import power_dojo_rt_mpsoc
    print('✓ Python module loaded successfully')
except Exception as e:
    print(f'✗ Error loading module: {e}')
    sys.exit(1)
"

# Run basic tests
echo -e "${YELLOW}Running basic tests...${NC}"

# Test with simulation fallback
echo -e "${YELLOW}Testing with software simulation...${NC}"
python3 -c "
import power_dojo_rt_mpsoc
env = power_dojo_rt_mpsoc.PowerDojoRTEnv(use_hardware=False)
obs, info = env.reset()
obs, reward, terminated, truncated, info = env.step([0.5])
print(f'Software simulation test: {obs}')
env.close()
"

# Test C library
echo -e "${YELLOW}Testing C library...${NC}"
if [ -f libpowerdojo.${LIB_EXT} ]; then
    echo "✓ C library built successfully"
else
    echo -e "${RED}✗ C library build failed${NC}"
    exit 1
fi

# Create symbolic links for easier development
echo -e "${YELLOW}Setting up development environment...${NC}"
if [ ! -L libpowerdojo.so ] && [ "$LIB_EXT" = "dylib" ]; then
    ln -sf libpowerdojo.dylib libpowerdojo.so
fi

# Generate documentation
echo -e "${YELLOW}Generating documentation...${NC}"
cat > README.md << EOF
# PowerDojo-RT: Real-Time Power Electronics Simulation

## Overview
PowerDojo-RT is a high-performance, real-time power electronics simulation environment
for Xilinx/AMD MPSoC platforms (Zynq UltraScale+).

## Architecture
- **Hardware**: VHDL simulation kernel with AXI-Lite interface
- **Host**: C library for low-level hardware control
- **Python**: Gymnasium environment for AI/ML applications

## Quick Start

### 1. Build System
\`\`\`bash
./build.sh
\`\`\`

### 2. Test Hardware Connection
\`\`\`bash
./powerdojo_test
\`\`\`

### 3. Run Python Example
\`\`\`bash
python3 power_dojo_rt_mpsoc.py
\`\`\`

## Usage Examples

### Basic Usage
\`\`\`python
import power_dojo_rt_mpsoc

# Create environment
env = power_dojo_rt_mpsoc.PowerDojoRTEnv(
    circuit_config={
        'vin': 12.0,
        'target_voltage': 5.0
    },
    use_hardware=True  # Set to False for simulation
)

# Run simulation
obs, info = env.reset()
obs, reward, terminated, truncated, info = env.step([0.5])
\`\`\`

### Training with RL
\`\`\`python
import gymnasium as gym
import numpy as np

env = gym.make('power_dojo_rt_mpsoc/PowerDojoRT-v0')
# Use your favorite RL algorithm here
\`\`\`

## File Structure
- \`power_dojo_kernel.vhd\` - VHDL hardware kernel
- \`host_controller.c\` - C host application
- \`power_dojo_rt_mpsoc.py\` - Python gymnasium wrapper
- \`Makefile\` - Build system
- \`build.sh\` - Automated build script

## Hardware Requirements
- Xilinx/AMD MPSoC (Zynq UltraScale+)
- Linux with UIO driver support
- AXI bus access

## Software Requirements
- GCC compiler
- Python 3.6+
- Gymnasium
- NumPy

## License
MIT License
EOF

echo -e "${GREEN}Build completed successfully!${NC}"
echo ""
echo "Next steps:"
echo "1. Test the hardware: ./powerdojo_test"
echo "2. Run Python example: python3 power_dojo_rt_mpsoc.py"
echo "3. Check README.md for detailed usage instructions"
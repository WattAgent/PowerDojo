# PowerDojo-RT Build System
# Makefile for compiling C library and running the system

# Compiler settings
CC = gcc
CFLAGS = -Wall -Wextra -std=c99 -O2 -fPIC
LDFLAGS = -shared

# Target settings
TARGET = libpowerdojo.so
TEST_TARGET = powerdojo_test
HEADER_TARGET = powerdojo.h

# Source files
SOURCES = host_controller.c
OBJECTS = $(SOURCES:.c=.o)

# Installation paths
PREFIX = /usr/local
LIBDIR = $(PREFIX)/lib
INCLUDEDIR = $(PREFIX)/include

# Python settings
PYTHON = python3
PIP = pip3

# Default target
all: $(TARGET)

# Build the shared library
$(TARGET): $(OBJECTS)
	@echo "Building shared library..."
	$(CC) $(LDFLAGS) -o $@ $^
	@echo "Library built: $@"

# Build object files
%.o: %.c
	$(CC) $(CFLAGS) -c $< -o $@

# Build test executable
test: $(TEST_TARGET)

$(TEST_TARGET): host_controller.c
	@echo "Building test executable..."
	$(CC) -DSTANDALONE_TEST -o $@ $< -lm

# Create header file
$(HEADER_TARGET):
	@echo "Creating header file..."
	@echo "#ifndef POWERDOJO_H" > $(HEADER_TARGET)
	@echo "#define POWERDOJO_H" >> $(HEADER_TARGET)
	@echo "" >> $(HEADER_TARGET)
	@echo "#include <stdint.h>" >> $(HEADER_TARGET)
	@echo "" >> $(HEADER_TARGET)
	@echo "typedef struct PowerDojoHardware PowerDojoHardware;" >> $(HEADER_TARGET)
	@echo "" >> $(HEADER_TARGET)
	@echo "PowerDojoHardware* initialize_accelerator();" >> $(HEADER_TARGET)
	@echo "int execute_step(PowerDojoHardware* hw, float duty_cycle_in, float vin_in, float* il_out, float* vc_out);" >> $(HEADER_TARGET)
	@echo "int reset_simulation(PowerDojoHardware* hw);" >> $(HEADER_TARGET)
	@echo "void cleanup(PowerDojoHardware* hw);" >> $(HEADER_TARGET)
	@echo "int test_hardware(PowerDojoHardware* hw);" >> $(HEADER_TARGET)
	@echo "" >> $(HEADER_TARGET)
	@echo "#endif // POWERDOJO_H" >> $(HEADER_TARGET)

# Install library and headers
install: $(TARGET) $(HEADER_TARGET)
	@echo "Installing library..."
	sudo cp $(TARGET) $(LIBDIR)/
	sudo cp $(HEADER_TARGET) $(INCLUDEDIR)/
	sudo ldconfig
	@echo "Installation complete"

# Run Python tests
python-test:
	@echo "Running Python tests..."
	$(PYTHON) -c "import power_dojo_rt_mpsoc; print('Python module loaded successfully')"

# Run test executable
run-test: $(TEST_TARGET)
	@echo "Running hardware test..."
	./$(TEST_TARGET)

# Run Python example
run-python:
	@echo "Running Python example..."
	$(PYTHON) power_dojo_rt_mpsoc.py

# Generate VHDL simulation testbench
testbench: power_dojo_kernel.vhd
	@echo "Creating VHDL testbench..."
	@echo "library ieee;" > power_dojo_kernel_tb.vhd
	@echo "use ieee.std_logic_1164.all;" >> power_dojo_kernel_tb.vhd
	@echo "use ieee.numeric_std.all;" >> power_dojo_kernel_tb.vhd
	@echo "" >> power_dojo_kernel_tb.vhd
	@echo "entity power_dojo_kernel_tb is" >> power_dojo_kernel_tb.vhd
	@echo "end entity;" >> power_dojo_kernel_tb.vhd
	@echo "" >> power_dojo_kernel_tb.vhd
	@echo "architecture test of power_dojo_kernel_tb is" >> power_dojo_kernel_tb.vhd
	@echo "    component power_dojo_kernel is" >> power_dojo_kernel_tb.vhd
	@echo "        port (" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_ACLK      : in  std_logic;" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_ARESETN   : in  std_logic;" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_AWADDR    : in  std_logic_vector(31 downto 0);" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_AWVALID   : in  std_logic;" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_AWREADY   : out std_logic;" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_WDATA     : in  std_logic_vector(31 downto 0);" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_WSTRB     : in  std_logic_vector(3 downto 0);" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_WVALID    : in  std_logic;" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_WREADY    : out std_logic;" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_BRESP     : out std_logic_vector(1 downto 0);" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_BVALID    : out std_logic;" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_BREADY    : in  std_logic;" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_ARADDR    : in  std_logic_vector(31 downto 0);" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_ARVALID   : in  std_logic;" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_ARREADY   : out std_logic;" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_RDATA     : out std_logic_vector(31 downto 0);" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_RRESP     : out std_logic_vector(1 downto 0);" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_RVALID    : out std_logic;" >> power_dojo_kernel_tb.vhd
	@echo "            S_AXI_RREADY    : in  std_logic" >> power_dojo_kernel_tb.vhd
	@echo "        );" >> power_dojo_kernel_tb.vhd
	@echo "    end component;" >> power_dojo_kernel_tb.vhd
	@echo "" >> power_dojo_kernel_tb.vhd
	@echo "    signal clk : std_logic := '0';" >> power_dojo_kernel_tb.vhd
	@echo "    signal rst : std_logic := '0';" >> power_dojo_kernel_tb.vhd
	@echo "    -- Add more signals as needed" >> power_dojo_kernel_tb.vhd
	@echo "" >> power_dojo_kernel_tb.vhd
	@echo "begin" >> power_dojo_kernel_tb.vhd
	@echo "    clk <= not clk after 5 ns;" >> power_dojo_kernel_tb.vhd
	@echo "    rst <= '1', '0' after 100 ns;" >> power_dojo_kernel_tb.vhd
	@echo "    -- Add test stimulus here" >> power_dojo_kernel_tb.vhd
	@echo "end architecture;" >> power_dojo_kernel_tb.vhd

# Clean build artifacts
clean:
	@echo "Cleaning build artifacts..."
	rm -f *.o $(TARGET) $(TEST_TARGET) $(HEADER_TARGET) power_dojo_kernel_tb.vhd
	@echo "Clean complete"

# Clean all including Python cache
distclean: clean
	@echo "Cleaning all artifacts..."
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -exec rm -rf {} +
	rm -rf build/ dist/ *.egg-info/

# Create development environment
dev-setup:
	@echo "Setting up development environment..."
	$(PIP) install -r requirements.txt 2>/dev/null || echo "No requirements.txt found"
	$(PIP) install gymnasium numpy matplotlib

# Check system requirements
check-system:
	@echo "Checking system requirements..."
	@$(CC) --version | head -1
	@$(PYTHON) --version
	@ls /dev/uio* 2>/dev/null || echo "No UIO devices found"
	@ls /dev/mem 2>/dev/null || echo "No /dev/mem access"

# Build documentation
docs:
	@echo "Generating documentation..."
	@echo "PowerDojo-RT Documentation" > README.md
	@echo "=========================" >> README.md
	@echo "" >> README.md
	@echo "## Build Instructions" >> README.md
	@echo "1. Build library: make" >> README.md
	@echo "2. Run tests: make run-test" >> README.md
	@echo "3. Run Python: make run-python" >> README.md
	@echo "4. Install: sudo make install" >> README.md

# Help
help:
	@echo "PowerDojo-RT Build System"
	@echo "========================="
	@echo ""
	@echo "Targets:"
	@echo "  all         - Build the shared library (default)"
	@echo "  test        - Build and run hardware test"
	@echo "  run-test    - Run hardware test executable"
	@echo "  run-python  - Run Python example"
	@echo "  install     - Install library and headers"
	@echo "  clean       - Clean build artifacts"
	@echo "  distclean   - Clean all artifacts"
	@echo "  dev-setup   - Setup development environment"
	@echo "  check-system - Check system requirements"
	@echo "  docs        - Generate documentation"
	@echo "  help        - Show this help"

.PHONY: all test install clean distclean dev-setup check-system docs help python-test run-test run-python testbench
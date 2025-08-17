#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/mman.h>
#include <errno.h>
#include <string.h>

// Register offsets (byte addresses)
#define REG_CONTROL_OFFSET      0x00
#define REG_DUTY_CYCLE_OFFSET   0x04
#define REG_VIN_OFFSET          0x08
#define REG_IL_STATE_OFFSET     0x0C
#define REG_VC_STATE_OFFSET     0x10
#define REG_IL_OUT_OFFSET       0x14
#define REG_VC_OUT_OFFSET       0x18

// Hardware base address (should match Vivado address map)
#define HARDWARE_BASE_ADDR 0xA0000000
#define MAPPED_SIZE        0x1000

// Fixed-point conversion functions
static inline uint32_t float_to_fixed16_16(float value) {
    return (uint32_t)((int32_t)(value * 65536.0f));
}

static inline float fixed16_16_to_float(uint32_t value) {
    return ((int32_t)value) / 65536.0f;
}

// Hardware context structure
typedef struct {
    void *mapped_base;
    volatile uint32_t *control_reg;
    volatile uint32_t *duty_cycle_reg;
    volatile uint32_t *vin_reg;
    volatile uint32_t *il_state_reg;
    volatile uint32_t *vc_state_reg;
    volatile uint32_t *il_out_reg;
    volatile uint32_t *vc_out_reg;
    int fd;
} PowerDojoHardware;

// Initialize the hardware accelerator
PowerDojoHardware* initialize_accelerator() {
    PowerDojoHardware *hw = malloc(sizeof(PowerDojoHardware));
    if (!hw) {
        fprintf(stderr, "Failed to allocate memory for hardware context\n");
        return NULL;
    }
    
    memset(hw, 0, sizeof(PowerDojoHardware));
    
    // Try to open UIO device first
    hw->fd = open("/dev/uio0", O_RDWR | O_SYNC);
    
    if (hw->fd < 0) {
        fprintf(stderr, "Failed to open /dev/uio0: %s\n", strerror(errno));
        fprintf(stderr, "Trying /dev/mem instead...\n");
        
        // Fallback to /dev/mem
        hw->fd = open("/dev/mem", O_RDWR | O_SYNC);
        if (hw->fd < 0) {
            fprintf(stderr, "Failed to open /dev/mem: %s\n", strerror(errno));
            free(hw);
            return NULL;
        }
        
        // Map memory region
        hw->mapped_base = mmap(NULL, MAPPED_SIZE, PROT_READ | PROT_WRITE, MAP_SHARED, 
                                hw->fd, HARDWARE_BASE_ADDR);
    } else {
        // Map UIO device memory
        hw->mapped_base = mmap(NULL, MAPPED_SIZE, PROT_READ | PROT_WRITE, MAP_SHARED, 
                                hw->fd, 0);
    }
    
    if (hw->mapped_base == MAP_FAILED) {
        fprintf(stderr, "Failed to map memory: %s\n", strerror(errno));
        close(hw->fd);
        free(hw);
        return NULL;
    }
    
    // Setup register pointers
    hw->control_reg    = (volatile uint32_t *)((uint8_t *)hw->mapped_base + REG_CONTROL_OFFSET);
    hw->duty_cycle_reg = (volatile uint32_t *)((uint8_t *)hw->mapped_base + REG_DUTY_CYCLE_OFFSET);
    hw->vin_reg        = (volatile uint32_t *)((uint8_t *)hw->mapped_base + REG_VIN_OFFSET);
    hw->il_state_reg  = (volatile uint32_t *)((uint8_t *)hw->mapped_base + REG_IL_STATE_OFFSET);
    hw->vc_state_reg  = (volatile uint32_t *)((uint8_t *)hw->mapped_base + REG_VC_STATE_OFFSET);
    hw->il_out_reg    = (volatile uint32_t *)((uint8_t *)hw->mapped_base + REG_IL_OUT_OFFSET);
    hw->vc_out_reg    = (volatile uint32_t *)((uint8_t *)hw->mapped_base + REG_VC_OUT_OFFSET);
    
    // Reset the hardware
    *(hw->control_reg) = 0;
    
    printf("Hardware accelerator initialized successfully\n");
    return hw;
}

// Execute one simulation step
int execute_step(PowerDojoHardware *hw, float duty_cycle_in, float vin_in, 
                 float *il_out, float *vc_out) {
    if (!hw) {
        fprintf(stderr, "Invalid hardware context\n");
        return -1;
    }
    
    // Convert inputs to fixed-point
    uint32_t duty_cycle_fixed = float_to_fixed16_16(duty_cycle_in);
    uint32_t vin_fixed = float_to_fixed16_16(vin_in);
    
    // Write input values
    *(hw->duty_cycle_reg) = duty_cycle_fixed;
    *(hw->vin_reg) = vin_fixed;
    
    // Set initial state if needed (for reset)
    if (*(hw->il_state_reg) == 0 && *(hw->vc_state_reg) == 0) {
        *(hw->il_state_reg) = float_to_fixed16_16(0.0f);
        *(hw->vc_state_reg) = float_to_fixed16_16(0.0f);
    }
    
    // Start simulation
    *(hw->control_reg) = 1;
    
    // Poll for completion
    int timeout = 1000000; // Timeout counter
    while ((*(hw->control_reg) & 0x2) == 0 && timeout > 0) {
        usleep(1); // Small delay to reduce CPU usage
        timeout--;
    }
    
    if (timeout == 0) {
        fprintf(stderr, "Simulation timeout\n");
        return -1;
    }
    
    // Read results
    uint32_t il_raw = *(hw->il_out_reg);
    uint32_t vc_raw = *(hw->vc_out_reg);
    
    // Convert back to float
    *il_out = fixed16_16_to_float(il_raw);
    *vc_out = fixed16_16_to_float(vc_raw);
    
    // Reset control register
    *(hw->control_reg) = 0;
    
    return 0;
}

// Reset the simulation state
int reset_simulation(PowerDojoHardware *hw) {
    if (!hw) {
        fprintf(stderr, "Invalid hardware context\n");
        return -1;
    }
    
    // Reset state registers
    *(hw->il_state_reg) = 0;
    *(hw->vc_state_reg) = 0;
    
    // Reset control
    *(hw->control_reg) = 0;
    
    return 0;
}

// Cleanup hardware resources
void cleanup(PowerDojoHardware *hw) {
    if (hw) {
        if (hw->mapped_base != MAP_FAILED) {
            munmap(hw->mapped_base, MAPPED_SIZE);
        }
        if (hw->fd >= 0) {
            close(hw->fd);
        }
        free(hw);
        printf("Hardware resources cleaned up\n");
    }
}

// Simple test function
int test_hardware(PowerDojoHardware *hw) {
    if (!hw) return -1;
    
    printf("Testing hardware accelerator...\n");
    
    float il, vc;
    
    // Test with simple values
    for (int i = 0; i < 5; i++) {
        float duty = 0.5f + (i * 0.1f);
        if (execute_step(hw, duty, 12.0f, &il, &vc) == 0) {
            printf("Step %d: duty=%.2f, il=%.4f, vc=%.4f\n", i, duty, il, vc);
        } else {
            printf("Step %d failed\n", i);
            return -1;
        }
    }
    
    printf("Hardware test completed successfully\n");
    return 0;
}

#ifdef STANDALONE_TEST
int main() {
    PowerDojoHardware *hw = initialize_accelerator();
    if (!hw) {
        fprintf(stderr, "Failed to initialize hardware\n");
        return 1;
    }
    
    test_hardware(hw);
    cleanup(hw);
    
    return 0;
}
#endif
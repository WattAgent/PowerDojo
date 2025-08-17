library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity power_dojo_kernel is
    port (
        -- AXI-Lite Slave Interface
        S_AXI_ACLK      : in  std_logic;
        S_AXI_ARESETN   : in  std_logic;
        
        -- AXI-Lite Write Address Channel
        S_AXI_AWADDR    : in  std_logic_vector(31 downto 0);
        S_AXI_AWVALID   : in  std_logic;
        S_AXI_AWREADY   : out std_logic;
        
        -- AXI-Lite Write Data Channel
        S_AXI_WDATA     : in  std_logic_vector(31 downto 0);
        S_AXI_WSTRB     : in  std_logic_vector(3 downto 0);
        S_AXI_WVALID    : in  std_logic;
        S_AXI_WREADY    : out std_logic;
        
        -- AXI-Lite Write Response Channel
        S_AXI_BRESP     : out std_logic_vector(1 downto 0);
        S_AXI_BVALID    : out std_logic;
        S_AXI_BREADY    : in  std_logic;
        
        -- AXI-Lite Read Address Channel
        S_AXI_ARADDR    : in  std_logic_vector(31 downto 0);
        S_AXI_ARVALID   : in  std_logic;
        S_AXI_ARREADY   : out std_logic;
        
        -- AXI-Lite Read Data Channel
        S_AXI_RDATA     : out std_logic_vector(31 downto 0);
        S_AXI_RRESP     : out std_logic_vector(1 downto 0);
        S_AXI_RVALID    : out std_logic;
        S_AXI_RREADY    : in  std_logic
    );
end entity;

architecture Behavioral of power_dojo_kernel is
    -- Internal registers for AXI-Lite interface
    signal awaddr  : std_logic_vector(31 downto 0);
    signal araddr  : std_logic_vector(31 downto 0);
    signal reg_wren : std_logic;
    signal reg_rden : std_logic;
    
    -- Register addresses (word addresses, not byte addresses)
    constant REG_CONTROL      : std_logic_vector(31 downto 0) := X"00000000";
    constant REG_DUTY_CYCLE   : std_logic_vector(31 downto 0) := X"00000001";
    constant REG_VIN          : std_logic_vector(31 downto 0) := X"00000002";
    constant REG_IL_STATE     : std_logic_vector(31 downto 0) := X"00000003";
    constant REG_VC_STATE     : std_logic_vector(31 downto 0) := X"00000004";
    constant REG_IL_OUT       : std_logic_vector(31 downto 0) := X"00000005";
    constant REG_VC_OUT       : std_logic_vector(31 downto 0) := X"00000006";
    
    -- Internal registers for simulation
    signal control_reg     : std_logic_vector(31 downto 0) := (others => '0');
    signal duty_cycle_reg  : std_logic_vector(31 downto 0) := (others => '0');
    signal vin_reg         : std_logic_vector(31 downto 0) := (others => '0');
    signal il_state_reg    : std_logic_vector(31 downto 0) := (others => '0');
    signal vc_state_reg    : std_logic_vector(31 downto 0) := (others => '0');
    signal il_out_reg      : std_logic_vector(31 downto 0) := (others => '0');
    signal vc_out_reg      : std_logic_vector(31 downto 0) := (others => '0');
    
    -- Fixed-point representation: 16.16 (16 integer bits, 16 fractional bits)
    -- Constants for simulation
    constant L_CONST  : signed(31 downto 0) := X"0000016A"; -- 22e-6 in 16.16 format
    constant C_CONST  : signed(31 downto 0) := X"000072B0"; -- 470e-6 in 16.16 format
    constant DT_CONST : signed(31 downto 0) := X"0000000A"; -- 1e-7 in 16.16 format
    constant R_LOAD   : signed(31 downto 0) := X"00004000"; -- 4.0 in 16.16 format
    
    -- Internal signals for fixed-point arithmetic
    signal il_state : signed(31 downto 0) := (others => '0');
    signal vc_state : signed(31 downto 0) := (others => '0');
    signal di_L     : signed(31 downto 0);
    signal dv_C     : signed(31 downto 0);
    
    -- Simulation control signals
    signal start_simulation : std_logic := '0';
    signal simulation_done  : std_logic := '0';

begin
    -- AXI-Lite interface logic
    -- Write address ready
    S_AXI_AWREADY <= '1' when (S_AXI_AWVALID = '1' and S_AXI_WVALID = '1') else '0';
    
    -- Write data ready
    S_AXI_WREADY <= '1' when (S_AXI_AWVALID = '1' and S_AXI_WVALID = '1') else '0';
    
    -- Write response
    S_AXI_BRESP <= "00"; -- OKAY response
    S_AXI_BVALID <= reg_wren;
    
    -- Read address ready
    S_AXI_ARREADY <= '1' when S_AXI_ARVALID = '1' else '0';
    
    -- Read data
    S_AXI_RRESP <= "00"; -- OKAY response
    S_AXI_RVALID <= reg_rden;
    
    -- Register write enable
    reg_wren <= S_AXI_AWVALID and S_AXI_WVALID and S_AXI_BREADY;
    
    -- Register read enable
    reg_rden <= S_AXI_ARVALID and S_AXI_RREADY;
    
    -- Capture write address
    process(S_AXI_ACLK)
    begin
        if rising_edge(S_AXI_ACLK) then
            if S_AXI_ARESETN = '0' then
                awaddr <= (others => '0');
            elsif S_AXI_AWVALID = '1' and S_AXI_WVALID = '1' then
                awaddr <= S_AXI_AWADDR;
            end if;
        end if;
    end process;
    
    -- Capture read address
    process(S_AXI_ACLK)
    begin
        if rising_edge(S_AXI_ACLK) then
            if S_AXI_ARESETN = '0' then
                araddr <= (others => '0');
            elsif S_AXI_ARVALID = '1' then
                araddr <= S_AXI_ARADDR;
            end if;
        end if;
    end process;
    
    -- Register write process
    process(S_AXI_ACLK)
    begin
        if rising_edge(S_AXI_ACLK) then
            if S_AXI_ARESETN = '0' then
                control_reg <= (others => '0');
                duty_cycle_reg <= (others => '0');
                vin_reg <= (others => '0');
                il_state_reg <= (others => '0');
                vc_state_reg <= (others => '0');
            elsif reg_wren = '1' then
                case awaddr(7 downto 2) is
                    when "000000" => control_reg <= S_AXI_WDATA;
                    when "000001" => duty_cycle_reg <= S_AXI_WDATA;
                    when "000010" => vin_reg <= S_AXI_WDATA;
                    when "000011" => il_state_reg <= S_AXI_WDATA;
                    when "000100" => vc_state_reg <= S_AXI_WDATA;
                    when others => null;
                end case;
            end if;
        end if;
    end process;
    
    -- Register read process
    process(araddr, control_reg, duty_cycle_reg, vin_reg, il_state_reg, vc_state_reg, il_out_reg, vc_out_reg)
    begin
        case araddr(7 downto 2) is
            when "000000" => S_AXI_RDATA <= control_reg;
            when "000001" => S_AXI_RDATA <= duty_cycle_reg;
            when "000010" => S_AXI_RDATA <= vin_reg;
            when "000011" => S_AXI_RDATA <= il_state_reg;
            when "000100" => S_AXI_RDATA <= vc_state_reg;
            when "000101" => S_AXI_RDATA <= il_out_reg;
            when "000110" => S_AXI_RDATA <= vc_out_reg;
            when others => S_AXI_RDATA <= (others => '0');
        end case;
    end process;
    
    -- Simulation control
    start_simulation <= control_reg(0);
    
    -- Main simulation process
    process(S_AXI_ACLK)
        variable vin_mul_duty : signed(63 downto 0);
        variable temp_di_L : signed(63 downto 0);
        variable temp_dv_C : signed(63 downto 0);
        variable temp_il_state : signed(31 downto 0);
        variable temp_vc_state : signed(31 downto 0);
    begin
        if rising_edge(S_AXI_ACLK) then
            if S_AXI_ARESETN = '0' then
                il_state <= (others => '0');
                vc_state <= (others => '0');
                il_out_reg <= (others => '0');
                vc_out_reg <= (others => '0');
                simulation_done <= '0';
            else
                -- Update state registers from external inputs
                il_state <= signed(il_state_reg);
                vc_state <= signed(vc_state_reg);
                
                -- Check for start signal
                if start_simulation = '1' and simulation_done = '0' then
                    -- Fixed-point arithmetic for simulation
                    -- di_L = (vin * duty_cycle - vc_state) / L_CONST * DT_CONST
                    vin_mul_duty := signed(vin_reg) * signed(duty_cycle_reg);
                    temp_di_L := (vin_mul_duty(47 downto 16) - shift_left(signed(vc_state), 16)) / L_CONST;
                    
                    -- dv_C = (il_state - vc_state / R_LOAD) / C_CONST * DT_CONST
                    temp_dv_C := (shift_left(signed(il_state), 16) - (shift_left(signed(vc_state), 16) / R_LOAD)) / C_CONST;
                    
                    -- Update states
                    temp_il_state := il_state + shift_right(temp_di_L * DT_CONST, 16);
                    temp_vc_state := vc_state + shift_right(temp_dv_C * DT_CONST, 16);
                    
                    -- Update registers
                    il_state <= temp_il_state;
                    vc_state <= temp_vc_state;
                    il_out_reg <= std_logic_vector(temp_il_state);
                    vc_out_reg <= std_logic_vector(temp_vc_state);
                    
                    -- Signal completion
                    simulation_done <= '1';
                elsif start_simulation = '0' then
                    -- Reset done signal when start is deasserted
                    simulation_done <= '0';
                end if;
            end if;
        end if;
    end process;
    
    -- Update control register with done status
    control_reg(1) <= simulation_done;

end architecture;
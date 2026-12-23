"""Controller (page 7, refs 7xx): STM32G0B1, USB-C, debug headers and the FPGA serial header."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *

GLOB = {'FPGA_DONE', 'FPGA_PROGRAMN', 'FPGA_INITN', 'JTAG_TMS', 'JTAG_TDI', 'JTAG_TDO', 'JTAG_TCK', 'MCU_SCK', 'MCU_MISO',
        'MCU_MOSI', 'MCU_CSN', 'MCU_IRQ', 'MCU_MUTE_REQ', 'MCLK_SEL', 'FPGA_RX', 'FPGA_TX', 'LED_STATUS', 'LED_USER',
        'CONV_RSTN', 'I2C_SCL', 'I2C_SDA'}
sh = new_sheet('Controller', power_nets=RAILS, global_nets=GLOB)
k = Kit(sh)
sh.text('CONTROLLER, USB AND DEBUG', 20, 15, 3)

sh.text('No crystal: the STM32 trims its clock from USB. Pins marked X are kept free for the later board.', 0, -13, 1.5)
sh.text('PC14 and PC15 must be open-drain. PA9 drives FPGA_RX through 2.2K, so a serial adapter on J704 wins.', 0, -10, 1.5)
NC = [11, 12, 13, 14, 19, 20, 22, 24, 25, 26, 27, 38, 42, 43, 44]        # AUX1-6, IR_IN, DISP_*, ENC_* on the full design
c = {p: 'NC' for p in NC}
c.update({1: 'FPGA_DONE', 2: 'FPGA_PROGRAMN', 3: 'FPGA_INITN', 4: '+3V3', 5: 'MCU_VREF', 6: '+3V3', 7: 'GND',
          8: 'JTAG_TMS', 9: 'JTAG_TDI', 10: 'MCU_NRST', 15: 'USB_VBUS_SENSE', 16: 'MCU_SCK', 17: 'MCU_MISO', 18: 'MCU_MOSI',
          21: 'MCLK_SEL', 23: 'JTAG_TDO', 28: 'LED_STATUS', 29: 'MCU_TX', 30: 'MCU_IRQ', 31: 'MCU_MUTE_REQ', 32: 'FPGA_TX',
          33: 'USB_DM', 34: 'USB_DP', 35: 'SWDIO', 36: 'SWCLK', 37: 'MCU_CSN', 39: 'JTAG_TCK', 40: 'LED_USER',
          41: 'CONV_RSTN', 45: 'I2C_SCL', 46: 'I2C_SDA', 47: 'DBG_TX', 48: 'DBG_RX'})
assert sorted(c) == list(range(1, 49))
sh.part('OHDSP_IC_MCUs:STM32G0B1CETx', 'U701', 0, 0, c, value='STM32G0B1CET6')
k.cap('C701', '+3V3', '4u7', near='U701')
k.cap('C702', '+3V3', '100n', near='U701')
k.cap('C703', '+3V3', '100n', near='U701')
k.bead('FB701', '+3V3', 'MCU_VREF', 600)
k.cap('C704', 'MCU_VREF', '1u')
k.cap('C705', 'MCU_VREF', '100n')
k.res('R701', 'MCU_TX', 'FPGA_RX', '2K2')

# ---- USB-C
sh.text('USB-C, device only: 5.1K on each CC pin. USB does not power the board; VBUS is only sensed.', 200, -10, 1.5)
sh.part('OHDSP_Connectors:USB_C_Receptacle_USB2.0_16P', 'J701', 200, 0,
        {**{p: 'USB_VBUS' for p in ('A4', 'A9', 'B4', 'B9')}, **{p: 'GND' for p in ('A1', 'A12', 'B1', 'B12', 'SH')},
         'A5': 'USB_CC1', 'B5': 'USB_CC2', 'A6': 'USB_DP', 'B6': 'USB_DP', 'A7': 'USB_DM', 'B7': 'USB_DM',
         'A8': 'NC', 'B8': 'NC'}, value='USB-C')
k.res('R702', 'USB_CC1', 'GND', '5K1', 200)
k.res('R703', 'USB_CC2', 'GND', '5K1', 200)
k.res('R704', 'USB_VBUS', 'USB_VBUS_SENSE', '56K', 200)
k.res('R705', 'USB_VBUS_SENSE', 'GND', '100K', 200)
k.cap('C706', 'USB_VBUS', '1u', 200)
sh.part('OHDSP_Discretes:USBLC6-2SC6', 'U702', 300, 0, {1: 'USB_DP', 6: 'USB_DP', 3: 'USB_DM', 4: 'USB_DM', 2: 'GND', 5: 'USB_VBUS'},
        value='USBLC6-2SC6')

# ---- debug
sh.text('SWD, 10-pin 1.27 mm. The STM32G0 has no SWO.', 200, 110, 1.5)
sh.part(V1 + 'CONN_02X05', 'J702', 200, 120, {1: '+3V3', 2: 'SWDIO', 3: 'GND', 4: 'SWCLK', 5: 'GND', 6: 'NC', 7: 'NC', 8: 'NC',
        9: 'GND', 10: 'MCU_NRST'}, value='STM32 SWD',
        fields={'Footprint': 'OHDSP-Electromech:PinHeader_2x05_P1.27mm_Vertical_SMD', 'MPN': 'FTSH-105-01-L-DV-K-A (Samtec)'})
sh.part(V1 + 'CONN_3x1', 'J703', 260, 120, {1: 'GND', 2: 'DBG_TX', 3: 'DBG_RX'}, value='STM32 DEBUG UART',
        fields={'Footprint': VFP + 'CONN_SIL_3', 'MPN': '3-way 2.54 mm header'})
sh.text('FPGA serial for a 3.3 V USB adapter: 2 = FPGA receives, 3 = FPGA sends.', 320, 107, 1.5)
sh.text('Power the board before plugging the adapter in.', 320, 110, 1.5)
sh.part(V1 + 'CONN_3x1', 'J704', 320, 120, {1: 'GND', 2: 'SER_IN', 3: 'SER_OUT'}, value='FPGA SERIAL',
        fields={'Footprint': VFP + 'CONN_SIL_3', 'MPN': '3-way 2.54 mm header'})
k.res('R706', 'SER_IN', 'FPGA_RX', '330R', 320, 120)
k.res('R707', 'SER_OUT', 'FPGA_TX', '330R', 320, 120)

SW = {'Footprint': VFP + 'SW_TACT_SMD', 'MPN': 'TSS644S (or V1 tact switch)'}
sh.text('Reset.', 0, 180, 1.5)
sh.part(V1 + 'SWITCH', 'SW701', 0, 190, {1: 'MCU_NRST', 2: 'GND'}, value='RESET', fields=SW)
k.cap('C707', 'MCU_NRST', '100n', 0, 190)
sh.text('Hold while resetting to start the USB loader (PA14 is SWCLK and BOOT0).', 100, 180, 1.5)
sh.part(V1 + 'SWITCH', 'SW702', 100, 190, {1: 'BOOT_R', 2: '+3V3'}, value='BOOT', fields=SW)
k.res('R708', 'BOOT_R', 'SWCLK', '1K', 100, 190)
finish(sh, 'Controller')

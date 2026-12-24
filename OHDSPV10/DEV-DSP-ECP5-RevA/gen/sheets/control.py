"""Control (page 10, refs 10xx): SPI host input, I2C, expansion header, LEDs and mounting holes."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *

EXP = [f'EXP{i}' for i in range(8)]
sh = new_sheet('Control', power_nets=RAILS, global_nets=set(EXP) | {f'LED{i}' for i in range(4)} | {
    'HOST_SCK', 'HOST_MOSI', 'HOST_MISO', 'HOST_CSN', 'I2C_SDA', 'I2C_SCL', 'I2C_RSTN', 'AUD_MUTE', 'LED_STATUS', 'LED_USER'})
k = Kit(sh)
odd = lambda n: {p: 'GND' for p in range(1, n, 2)}
sh.text('CONTROL HEADERS AND LEDS', 20, 15, 3)
sh.text('SPI host in: this board is the slave. RST and MUTE go to test points only.', 0, -10, 1.5)
sh.part(V1 + 'CONN_02X06', 'J1001', 0, 0, {**odd(12), 2: 'HOST_MISO_R', 4: 'HOST_SCK', 6: 'HOST_MOSI', 8: 'HOST_CSN',
        10: 'HOST_RST', 12: 'HOST_MUTE'}, value='SPI HOST', bus=True,
        fields={'Footprint': VFP + 'CONN_DIL_2X6_BOX_1MM', 'MPN': '2x6 2.54 mm boxed header'})
k.res('R1001', 'HOST_MISO', 'HOST_MISO_R', '33R')
k.tp('TP1001', 'HOST_RST', 60, 0)
k.tp('TP1002', 'HOST_MUTE', 90, 0)

sh.text('I2C for converters. AUD_MUTE high = muted; the pull-up keeps it muted while the FPGA loads.', 150, -10, 1.5)
sh.part(V1 + 'CONN_02X04', 'J1002', 150, 0, {**odd(8), 2: 'I2C_SDA', 4: 'I2C_SCL', 6: 'I2C_RSTN', 8: 'AUD_MUTE'}, value='I2C',
        bus=True, fields={'Footprint': VFP + 'CONN_DIL_2X4_BOX_1MM', 'MPN': '2x4 2.54 mm boxed header'})
k.res('R1002', 'I2C_SDA', '+3V3', '2K2', 150)
k.res('R1003', 'I2C_SCL', '+3V3', '2K2', 150)
k.res('R1004', 'AUD_MUTE', '+3V3', '2K2', 150)
k.res('R1013', 'I2C_RSTN', '+3V3', '10K', 150)          # driven open-drain by the STM32; separate from the I2S resets

sh.text('Expansion: eight FPGA pins, 3.3 V only.', 0, 110, 1.5)
c = {p: f'X_{n}' for p, n in zip([1, 2, 3, 4, 7, 8, 9, 10], EXP)}
sh.part(V1 + 'CONN_02X06', 'J1003', 0, 120, {**c, 5: 'GND', 6: 'GND', 11: '+3V3', 12: '+3V3'}, value='EXPANSION',
        fields={'Footprint': VFP + 'CONN_DIL_2X6_1MM', 'MPN': '2x6 2.54 mm header'})
for i, n in enumerate(EXP):
    k.res(f'R{1005 + i}', n, f'X_{n}', '33R', 0, 120)

sh.text('Mounting holes, and LEDs: four on the FPGA, two on the STM32.', 150, 110, 1.5)
for i, (n, col) in enumerate([('LED0', 'Green'), ('LED1', 'Green'), ('LED2', 'Green'), ('LED3', 'Green'),
                              ('LED_STATUS', 'Green'), ('LED_USER', 'Blue')]):
    k.led(1021 + i, n, col, 150, 120)
for i in range(4):
    sh.part(V1 + 'MNT_HOLE', f'H{1001 + i}', 150 + 20 * i, 200, {}, value='M3', fields={'Footprint': VFP + 'MNT_HOLE_3.2mm'})
finish(sh, 'Control')

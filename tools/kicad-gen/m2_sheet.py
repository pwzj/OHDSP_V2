"""OHDSP V10 Streamer – PCIe / M.2 Key E sheet: U1 unit 5 (COMBOPHY PCIe Gen2 x1, USB2 PHY pins), 100 MHz refclk
(as ST MB1936 USB_PCIe sheet: DSC557 + 0R options), M.2 2230 Key E Wi-Fi/BT socket.
Moves U1 unit 5 off the root sheet."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from schgen import Lib, Sheet
from rootsheet import add_sheet

ROOT = sys.argv[1]
LIBS = ROOT + '/kicad-libs-v10/'
PRJ = ROOT + '/OHDSPV10/DEV-Streamer-STM32MP257F/KiCad-Project/'
ROOT_UUID = '4adbd8ad-5cae-4740-806e-c9aba1b6a05f'
SHEET_UUID = '3e7b1d95-6a2c-4f80-b4d1-8c5e2a9f7b36'
FILE_UUID = 'd4b6f8a0-7c3e-4a19-8b2d-6e4f0a2c8d51'

lib = Lib({'OHDSP_V1_Symbols': LIBS + 'OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym',
           'OHDSP_PWR_V10': LIBS + 'OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym',
           'OHDSP_Connectors': LIBS + 'OHDSP_Connectors/OHDSP_Connectors.kicad_sym',
           'OHDSP_IC_Clock': LIBS + 'OHDSP_IC_Clock/OHDSP_IC_Clock.kicad_sym',
           'OHDSP_IC_MCUs': LIBS + 'OHDSP_IC_MCUs/OHDSP_IC_MCUs.kicad_sym'})
sh = Sheet(lib, 'Streamer-STM32MP257F', f'/{ROOT_UUID}/{SHEET_UUID}', 'OHDSP_PWR_V10')
sh.power_nets = {'GND', '+3V3'}
sh.global_nets = {'USBH_DP', 'USBH_DM', 'USB3DR_DP', 'USB3DR_DM', 'UCPD1_CC1', 'UCPD1_CC2',
                  'PCIE_CLKREQn', 'PCIE_PERSTn', 'PCIE_WAKEn', 'M2_W_DISABLE1n', 'M2_W_DISABLE2n',
                  'M2_UART_TX', 'M2_UART_RX', 'M2_UART_RTS', 'M2_UART_CTS'}
V1 = 'OHDSP_V1_Symbols:'
FP = {'C0201': 'OHDSP-Passives:C_0201_0603Metric', 'C0402': 'OHDSP-Passives:C_0402_1005Metric',
      'C0805': 'OHDSP-Passives:C_0805_2012Metric', 'R0402': 'OHDSP-Passives:R_0402_1005Metric',
      'R0805': 'OHDSP-Passives:R_0805_2012Metric'}

def res(ref, x, y, a, b, val, mpn, dnp=False, size='0402'):
    sh.part(V1 + 'R', ref, x, y, {1: a, 2: b}, value=val, dnp=dnp, fields={'Footprint': FP['R' + size], 'MPN': mpn})

def cap(ref, x, y, a, val, mpn, b='GND', size='0402', volt='10V'):
    sh.part(V1 + 'C', ref, x, y, {1: a, 2: b}, value=f'{val}/{volt}', fields={'Footprint': FP['C' + size], 'MPN': mpn})

R0, R10K, R200, R49 = 'RC0402JR-070RL', 'RC0402FR-0710KL', 'RC0402FR-07200RL', 'RC0402FR-0749R9L'
C100N, C100N0201, C22U = 'CC0402KRX7R7BB104', 'GRM033R61A104KE15', 'GRM21BR61A226ME44'

sh.text('OHDSP V10 STREAMER - PCIe Gen2 x1 -> M.2 2230 KEY E (Wi-Fi / BT), USB PHY pins (U1 unit 5)', 20, 15, 3)

# ---- MPU unit 5
MPU = {'AA19': 'COMBO_TXP', 'AB19': 'COMBO_TXN', 'AA20': 'PCIE_RXP', 'AB20': 'PCIE_RXN',
       'Y18': 'PCIE_CLKIN_P', 'AA18': 'PCIE_CLKIN_N', 'AA21': 'PCIE_CLKOUT_P', 'AB21': 'PCIE_CLKOUT_N',
       'Y20': 'COMBOPHY_REXT', 'AA16': 'USBH_DP', 'AB16': 'USBH_DM', 'W17': 'USB3DR_DP', 'Y17': 'USB3DR_DM',
       'T15': 'UCPD1_CC1', 'T17': 'UCPD1_CC2', 'V16': 'USBH_TXRTUNE', 'V17': 'USB3DR_TXRTUNE', 'U16': 'NC'}
assert set(MPU) == set(lib.pins('OHDSP_IC_MCUs:STM32MP257FAI3', 5))
sh.part('OHDSP_IC_MCUs:STM32MP257FAI3', 'U1', 60, 70, MPU, unit=5, value='STM32MP257FAI3',
        fields={'Footprint': 'OHDSP-ICs-Semis:TFBGA436_STM'})
res('R701', 150, 45, 'COMBOPHY_REXT', 'GND', '200R 1%', R200)
res('R702', 163, 45, 'USBH_TXRTUNE', 'GND', '200R 1%', R200)
res('R703', 176, 45, 'USB3DR_TXRTUNE', 'GND', '200R 1%', R200)
sh.text('PHY bias resistors (EV1 R285/R274/R287): place next to the balls.', 140, 100, 1.5)
sh.text('USB3DR runs USB2-only (peripheral port) so the COMBOPHY is free for PCIe.', 140, 104, 1.5)
cap('C701', 150, 75, 'COMBO_TXP', '100nF', C100N0201, 'PCIE_TXP', '0201')
cap('C702', 163, 75, 'COMBO_TXN', '100nF', C100N0201, 'PCIE_TXN', '0201')
sh.text('Host TX AC caps (EV1 C97/C98). RX caps are on the card.', 140, 108, 1.5)

# ---- 100 MHz HCSL refclk (EV1 U33 + 0R options)
X, Y = 30, 150
sh.text('100 MHz REFCLK (as EV1): DSC557 OUT0 -> MPU PCIE_CLKIN, OUT1 -> M.2 REFCLK.', X, Y - 12, 1.5)
sh.text('Option B: fit R712/R713 (MPU PCIE_CLKOUT -> M.2) and R714/R715 (CLKOUT -> CLKIN); omit U702 and R706-R711.', X, Y - 8.5, 1.5)
sh.text('Check R708/R709 49R9 against the DSC557 output option (HCSL vs LP-HCSL) before build.', X, Y - 5, 1.5)
sh.part('OHDSP_IC_Clock:DSC557-0344FI0', 'U702', X + 30, Y + 30,
        {1: 'CLK_OE', 12: 'CLK_VDD', 13: 'CLK_VDD', 11: 'CLK0_P', 10: 'CLK0_N', 8: 'CLK1_P', 9: 'CLK1_N',
         2: 'GND', 3: 'GND', 4: 'GND', 5: 'GND', 6: 'GND', 7: 'GND', 14: 'GND', 15: 'GND'},
        value='DSC557-0344FI0', bus=True, fields={'MPN': 'DSC557-0344FI0-T (Microchip)'})
res('R704', X + 80, Y + 10, '+3V3', 'CLK_VDD', '0R', R0)
cap('C703', X + 93, Y + 10, 'CLK_VDD', '100nF', C100N)
cap('C704', X + 106, Y + 10, 'CLK_VDD', '100nF', C100N)
res('R705', X + 119, Y + 10, 'CLK_OE', 'CLK_VDD', '10K', R10K)
res('R706', X + 80, Y + 40, 'CLK0_P', 'PCIE_CLKIN_P', '0R', R0)
res('R707', X + 93, Y + 40, 'CLK0_N', 'PCIE_CLKIN_N', '0R', R0)
res('R708', X + 106, Y + 40, 'PCIE_CLKIN_P', 'GND', '49R9', R49)
res('R709', X + 119, Y + 40, 'PCIE_CLKIN_N', 'GND', '49R9', R49)
res('R710', X + 80, Y + 70, 'CLK1_P', 'M2_REFCLK_P', '0R', R0)
res('R711', X + 93, Y + 70, 'CLK1_N', 'M2_REFCLK_N', '0R', R0)
res('R712', X + 106, Y + 70, 'PCIE_CLKOUT_P', 'M2_REFCLK_P', '0R', R0, dnp=True)
res('R713', X + 119, Y + 70, 'PCIE_CLKOUT_N', 'M2_REFCLK_N', '0R', R0, dnp=True)
res('R714', X + 132, Y + 70, 'PCIE_CLKOUT_P', 'PCIE_CLKIN_P', '0R', R0, dnp=True)
res('R715', X + 145, Y + 70, 'PCIE_CLKOUT_N', 'PCIE_CLKIN_N', '0R', R0, dnp=True)

# ---- M.2 Key E socket
X, Y = 300, 120
sh.text('M.2 2230 KEY E: PCIe x1 Wi-Fi + UART Bluetooth (UART8). USB/SDIO/PCM pins unused.', X - 32, Y + 62, 1.5)
sh.text('+3V3_M2 from PMIC BUCK7 (+3V3): Wi-Fi peaks ~1 A - check BUCK7 budget / fit a dedicated buck if needed.', X - 32, Y + 66, 1.5)
J = {}
for p in (1, 7, 18, 33, 39, 45, 51, 57, 63, 69, 75): J[p] = 'GND'
for p in (2, 4, 72, 74): J[p] = '+3V3_M2'
J.update({35: 'PCIE_TXP', 37: 'PCIE_TXN', 41: 'PCIE_RXP', 43: 'PCIE_RXN', 47: 'M2_REFCLK_P', 49: 'M2_REFCLK_N',
          52: 'PCIE_PERSTn', 53: 'PCIE_CLKREQn', 55: 'PCIE_WAKEn', 56: 'M2_W_DISABLE1n', 54: 'M2_W_DISABLE2n',
          22: 'M2_UART_RXD', 32: 'M2_UART_TXD', 34: 'M2_UART_CTS_P', 36: 'M2_UART_RTS_P', 50: 'M2_SUSCLK'})
for p in lib.pins('OHDSP_Connectors:Bus_M.2_Socket_E', 1):
    J.setdefault(int(p), 'NC')
sh.part('OHDSP_Connectors:Bus_M.2_Socket_E', 'J701', X, Y, J, value='M.2 Key E 2230', bus=True,
        fields={'MPN': 'TE 2199230-4 or equiv. M.2 Key E socket + 2230 standoff'})
res('R716', X - 90, Y - 60, '+3V3', '+3V3_M2', '0R 2A', 'RC0805JR-070RL', size='0805')
cap('C705', X - 77, Y - 60, '+3V3_M2', '22uF', C22U, size='0805')
cap('C706', X - 64, Y - 60, '+3V3_M2', '22uF', C22U, size='0805')
cap('C707', X - 51, Y - 60, '+3V3_M2', '100nF', C100N)
cap('C708', X - 38, Y - 60, '+3V3_M2', '100nF', C100N)
# sideband pull-ups (open-drain card outputs / default radios on)
res('R717', X - 90, Y - 35, 'PCIE_CLKREQn', '+3V3', '10K', R10K)
res('R718', X - 77, Y - 35, 'PCIE_WAKEn', '+3V3', '10K', R10K)
res('R719', X - 64, Y - 35, 'PCIE_PERSTn', 'GND', '10K', R10K)
res('R720', X - 51, Y - 35, 'M2_W_DISABLE1n', '+3V3', '10K', R10K)
res('R721', X - 38, Y - 35, 'M2_W_DISABLE2n', '+3V3', '10K', R10K)
res('R722', X + 85, Y + 20, 'M2_SUSCLK', 'GND', '10K', R10K, dnp=True)
sh.text('SUSCLK 32 kHz optional (R722 DNP placeholder).', X + 50, Y + 33, 1.25)
# BT UART with 0R straight / crossover option (module-referenced pin names)
UX, UY = X - 90, Y + 25
sh.text('UART: fitted = card UART_TXD -> MPU RX. Swap to R727-R730 if the card names pins host-side.', UX, UY + 62, 1.5)
res('R723', UX, UY + 5, 'M2_UART_TXD', 'M2_UART_RX', '0R', R0)
res('R724', UX + 13, UY + 5, 'M2_UART_RXD', 'M2_UART_TX', '0R', R0)
res('R725', UX + 26, UY + 5, 'M2_UART_CTS_P', 'M2_UART_RTS', '0R', R0)
res('R726', UX + 39, UY + 5, 'M2_UART_RTS_P', 'M2_UART_CTS', '0R', R0)
res('R727', UX, UY + 28, 'M2_UART_TXD', 'M2_UART_TX', '0R', R0, dnp=True)
res('R728', UX + 13, UY + 28, 'M2_UART_RXD', 'M2_UART_RX', '0R', R0, dnp=True)
res('R729', UX + 26, UY + 28, 'M2_UART_CTS_P', 'M2_UART_CTS', '0R', R0, dnp=True)
res('R730', UX + 39, UY + 28, 'M2_UART_RTS_P', 'M2_UART_RTS', '0R', R0, dnp=True)

# CLK_VDD and +3V3_M2 are fed through 0R links (passive): flag them for ERC
for net, fx, fy in [('CLK_VDD', 160.02, 132.08), ('+3V3_M2', 200.66, 25.4)]:
    sh.label(net, fx, fy, 0); sh.wire(fx, fy, fx, fy + 5.08); sh.flag(fx, fy + 5.08, 180)

sh.write(PRJ + 'PCIe_M2.kicad_sch', FILE_UUID)
json.dump({f'{a}.{b}': n for (a, b), n in sh.expected.items()}, open(HERE + '/m2_expected.json', 'w'), indent=0)
add_sheet(PRJ, 'PCIe_M2', SHEET_UUID, 9, 264.16, 127, remove_units=(5,))
print('PCIe_M2: connections', len(sh.expected))

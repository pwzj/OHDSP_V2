"""Board configuration - the only file you must edit when starting a new board.

Everything else in gen/ reads this file. Paths are relative to the KiCad-Project folder, the same way
KiCad writes them with ${KIPRJMOD}; the board folder is expected at OHDSPV10/<board folder>/.
"""

# KiCad project name: files are KiCad-Project/<BOARD>.kicad_pro / .kicad_sch
BOARD = 'DSP-ECP5-RevA'

# Title block (root sheet and every sub-sheet)
TITLE = 'OHDSP V10 Tile DSP'
COMPANY = 'OHDSP'
REV = 'A'

# Sub-sheets in page order (page 1 is the root). Each entry: (sheet name, script in gen/sheets/).
# The sheet name is also the file name: KiCad-Project/<name>.kicad_sch.
# Ref designator convention: page N uses refs N00..N99 (page 2 -> R201, C201, U201 ...).
SHEETS = [
    ('Power_Input', 'power_input.py'),
    ('Power_Rails', 'power_rails.py'),
    ('FPGA_Power_Config', 'fpga_power_config.py'),
    ('FPGA_IO', 'fpga_io.py'),
    ('SDRAM', 'sdram.py'),
    ('Controller', 'controller.py'),
    ('Clocks', 'clocks.py'),
    ('I2S_Headers', 'i2s_headers.py'),
    ('Control', 'control.py'),
]

# Library tables written into KiCad-Project (sym-lib-table / fp-lib-table) and used by the generator.
# nickname -> (path relative to KiCad-Project, description)
LIBS = '../../../kicad-libs-v10'
SYM_LIBS = {
    'OHDSP_V1_Symbols': (LIBS + '/OHDSP_V1_Converted/OHDSP_V1_Symbols.kicad_sym', 'OHDSP V1 symbols converted to KiCad 10'),
    'OHDSP_PWR_V10':    (LIBS + '/OHDSP_PWR_V10/OHDSP_PWR_V10.kicad_sym', 'Power rail symbols'),
    'OHDSP_IC_Power':   (LIBS + '/OHDSP_IC_Power/OHDSP_IC_Power.kicad_sym', 'PMICs and regulators'),
    'OHDSP_IC_FPGA':   (LIBS + '/OHDSP_IC_FPGA/OHDSP_IC_FPGA.kicad_sym', 'FPGAs'),
    'OHDSP_IC_MCUs':    (LIBS + '/OHDSP_IC_MCUs/OHDSP_IC_MCUs.kicad_sym', 'MPUs / MCUs'),
    'OHDSP_IC_Memory':  (LIBS + '/OHDSP_IC_Memory/OHDSP_IC_Memory.kicad_sym', 'DRAM / flash'),
    'OHDSP_IC_Clock':   (LIBS + '/OHDSP_IC_Clock/OHDSP_IC_Clock.kicad_sym', 'Clock generators'),
    'OHDSP_IC_Interface': (LIBS + '/OHDSP_IC_Interface/OHDSP_IC_Interface.kicad_sym', 'Interface ICs'),
    'OHDSP_Discretes':  (LIBS + '/OHDSP_Discretes/OHDSP_Discretes.kicad_sym', 'Diodes, transistors'),
    'OHDSP_Connectors': (LIBS + '/OHDSP_Connectors/OHDSP_Connectors.kicad_sym', 'Connectors'),
}
FP_LIBS = {
    'OHDSP-ICs-Semis':     (LIBS + '/Footprints/OHDSP-ICs-Semis.pretty', 'IC packages'),
    'OHDSP-Passives':      (LIBS + '/Footprints/OHDSP-Passives.pretty', 'R/C/L/fuse/LED'),
    'OHDSP-V1-Footprints': (LIBS + '/Footprints/OHDSP-V1-Footprints.pretty', 'OHDSP V1 footprints converted to KiCad 10'),
    'OHDSP-Electromech':   (LIBS + '/Footprints/OHDSP-Electromech.pretty', 'Connectors and switches'),
}

# Power symbol library: every net in a sheet's power_nets must exist as a symbol in it.
POWER_LIB = 'OHDSP_PWR_V10'

"""Audio_34 (page 4, refs 4xx): PGA4311 for channels 3 and 4."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *

audio_sheet("Audio_34", 4, 3, 4, "PGA_CHAIN", "PGA_SDO")

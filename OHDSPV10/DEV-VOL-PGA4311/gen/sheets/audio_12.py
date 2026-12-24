"""Audio_12 (page 3, refs 3xx): PGA4311 for channels 1 and 2."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from parts import *

audio_sheet("Audio_12", 3, 1, 2, "PGA_SDI", "PGA_CHAIN")

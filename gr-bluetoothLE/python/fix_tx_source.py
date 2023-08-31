#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2023 gr-bluetoothLE author.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#


import numpy
from gnuradio import gr

class fix_tx_source(gr.sync_block):
    """
    docstring for block fix_tx_source
    """
    def __init__(self, file_loc):
        gr.sync_block.__init__(self,
            name="fix_tx_source",
            in_sig=None,
            out_sig=[numpy.complex64])
        self.file_loc = file_loc
        self.tx_wave = numpy.load(self.file_loc)
        self.tx_wave_len = len(self.tx_wave)
        print(f"load data shape: {self.tx_wave.shape}, len: {self.tx_wave_len}")


    def work(self, input_items, output_items):
        out = output_items[0]
        out[0:self.tx_wave_len] = self.tx_wave
        """
        for k in range(1500):
            out[k] = k+1j*k
        """
        return len(output_items[0])
        """
        if len(out) >= self.tx_wave_len:
            out[0:self.tx_wave_len] = self.tx_wave
            return len(output_items[0][:])
        else:
            return (0)
        """

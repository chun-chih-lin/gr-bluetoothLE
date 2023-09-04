#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2023 gr-bluetoothLE author.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#


import numpy as np
from gnuradio import gr

class wave_mean(gr.sync_block):
    """
    docstring for block wave_mean
    """
    def __init__(self):
        gr.sync_block.__init__(self,
            name="wave_mean",
            in_sig=[np.complex64],
            out_sig=[np.complex64])

    def work(self, input_items, output_items):
        in0 = input_items[0]
        out = output_items[0]

        out[:] = in0 - (np.mean(in0.real) + 1j*np.mean(in0.imag))
        return len(output_items[0])

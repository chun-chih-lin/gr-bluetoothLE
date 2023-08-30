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
    def __init__(self):
        gr.sync_block.__init__(self,
            name="fix_tx_source",
            in_sig=None,
            out_sig=[numpy.complex64])


    def work(self, input_items, output_items):
        out = output_items[0]
        # <+signal processing here+>
        out[:] = np.load("../../python/bluetooth/numpy_gen_tx.npy")
        return len(output_items[0])

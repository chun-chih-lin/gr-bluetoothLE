#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2023 gr-bluetoothLE author.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#


import numpy
from gnuradio import gr

class char_sink(gr.sync_block):
    """
    docstring for block char_sink
    """
    def __init__(self):
        gr.sync_block.__init__(self,
            name="char_sink",
            in_sig=[numpy.float32],
            out_sig=None)


    def work(self, input_items, output_items):
        in0 = input_items[0]
        print(f"in: {in0}")
        # <+signal processing here+>
        return len(input_items[0])

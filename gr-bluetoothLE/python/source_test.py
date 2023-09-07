#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2023 gr-bluetoothLE author.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#


import numpy
from gnuradio import gr

class source_test(gr.sync_block):
    """
    docstring for block source_test
    """
    def __init__(self):
        gr.sync_block.__init__(self,
            name="source_test",
            in_sig=None,
            out_sig=[numpy.float32])


    def work(self, input_items, output_items):
        out = output_items[0]
        return len(output_items[0])

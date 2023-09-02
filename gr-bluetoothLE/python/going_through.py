#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2023 gr-bluetoothLE author.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#


import numpy
from gnuradio import gr

class going_through(gr.basic_block):
    """
    docstring for block going_through
    """
    def __init__(self):
        gr.basic_block.__init__(self,
            name="going_through",
            in_sig=[numpy.complex64, numpy.complex64],
            out_sig=[numpy.complex64])
        self.debug_state = 0

    def forecast(self, noutput_items, ninputs):
        # ninputs is the number of input connections
        # setup size of input_items[i] for work call
        # the required number of input items is returned
        #   in a list where each element represents the
        #   number of required items for each input
        ninput_items_required = [noutput_items, noutput_items]
        if not self.debug_state:
            print(f"ninput_items_required: {ninput_items_required}")
        return ninput_items_required

    def general_work(self, input_items, output_items):
        out = output_items[0]
        in0 = input_items[0]
        in1 = input_items[1]
        ninput_items = min([len(in0), len(in1)])
        noutput_items = min(len(output_items[0]), ninput_items)

        if not self.debug_state:
            self.debug_state = 1
            print(f"in0: {len(in0)}/{len(input_items[0])}, in1: {len(in1)}/{len(input_items[1])}")
            print(f"ninput_items: {ninput_items}, noutput_items: {noutput_items}")

        consume_i = 0
        while consume_i < ninput_items and consume_i < noutput_items:
            out[consume_i] = in0[consume_i] + in1[consume_i]
            consume_i += 1
    
        self.consume(0, consume_i)
        self.consume(1, consume_i)
        return consume_i


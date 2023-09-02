#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2023 gr-bluetoothLE author.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#


import numpy as np
from gnuradio import gr


class packet_detect(gr.basic_block):
    """
    docstring for block packet_detect
    """
    def __init__(self, threshold, min_plateau):
        gr.basic_block.__init__(self,
            name="packet_detect",
            in_sig=[np.complex64, np.float32],
            out_sig=[np.complex64])
        
        self.threshold = threshold
        self.min_plateau = min_plateau
        self.plateau_count = 0
        self.is_searching = 1  # 1: SEARCH, 0: COPY
        self.num_copy = 0
        self.MIN_GAP = 200
        self.MAX_SAMPLES = 15000

        self.debug_init = 1
    
    
    def forecast(self, noutput_items, ninputs):
        ninput_items_required = [noutput_items] * ninputs
        return ninput_items_required
    

    def general_work(self, input_items, output_items):
        # For this sample code, the general block is made to behave like a sync block
        in0 = input_items[0]
        in_cor = input_items[1]
        out = output_items[0]

        ninput_items = min([len(items) for items in input_items])
        noutput_items = min(len(output_items[0]), ninput_items)

        if self.debug_init:
            print(f"ninput_items: {ninput_items}/{len(in0)}, {len(in_cor)}, noutput_items: {noutput_items}")
            self.debug_init = 0


        # -------------------------------------------------------
        # Iterate through all the input to find the starting point that longer than min_plateau
        if self.is_searching:
            # SEARCH state
            consume_i = 0
            for i in range(min(ninput_items, noutput_items)):
                consume_i = i
                if in_cor[i] > self.threshold:
                    if self.plateau_count < self.min_plateau:
                        self.plateau_count += 1
                    else:
                        # Set the state to COPY
                        self.is_searching = 0
                        # Reset the plateau
                        self.plateau_count = 0
                        # Reset the number of copy
                        self.num_copy = 0
                        #print("Find Something!")
                        break
                else:
                    # Reset the plateau
                    self.plateau_count = 0
            self.consume_each(consume_i)
            return 0
        else:
            # COPY state
            consume_o = 0
            while consume_o < ninput_items and consume_o < noutput_items and self.num_copy < self.MAX_SAMPLES:
                if in_cor[consume_o] > self.threshold:
                    if self.plateau_count < self.min_plateau:
                        self.plateau_count += 1
                    elif self.num_copy > self.MIN_GAP:
                        # Reset the plateau
                        self.plateau_count = 0
                        # Reset the number of copy
                        self.num_copy = 0
                        # print("Find Something!")
                        break
                else:
                    # Reset the plateau
                    self.plateau_count = 0

                out[consume_o] = in0[consume_o]
                consume_o += 1
                self.num_copy += 1
                pass

            if self.num_copy == self.MAX_SAMPLES:
                self.is_searching = 1

            #print(f"Copied: {consume_o}")
            self.consume_each(consume_o)
            return consume_o

        # -------------------------------------------------------
        # output_items[0][:noutput_items] = input_items[0][:noutput_items]
        # self.consume_each(noutput_items)
        # It must have some error to here
        print("Unknown Error Happened!!!")
        return 0


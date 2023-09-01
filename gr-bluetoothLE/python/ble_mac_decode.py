#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2023 gr-bluetoothLE author.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#


import numpy as np
from gnuradio import gr

import pmt

class ble_mac_decode(gr.basic_block):
    """
    docstring for block ble_mac_decode
    """
    def __init__(self):
        gr.basic_block.__init__(self,
            name="ble_mac_decode",
            in_sig=[np.float32],
            out_sig=None)
        
        self.PREAMBLE = self.get_preamble()
        self.ACC_ADDR = self.get_access_address()
        self.ACC_ADDR_LEN = 32

        self.message_port_register_out(pmt.string_to_symbol("mac out"))

    def get_preamble(self):
        return np.array([0, 1, 0, 1, 0, 1, 0, 1], dtype=int)

    def get_access_address(self):
        return np.array([0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 1, 1, 0, 0, 0, 1], dtype=int)

    def forecast(self, noutput_items, ninputs):
        # ninputs is the number of input connections
        # setup size of input_items[i] for work call
        # the required number of input items is returned
        #   in a list where each element represents the
        #   number of required items for each input
        ninput_items_required = [noutput_items] * ninputs
        return ninput_items_required

    def parse_demod_gmsk(self, bit_ary):
        frame_start_idx = None
        for k in range(len(bit_ary)):
            if k+8 >= len(bit_ary):
                return False
            elif np.array_equal(bit_ary[k:k+8], self.PREAMBLE):
                frame_start_idx = k
                break
    
        if frame_start_idx is None:
            return False

        acc_addr_idx = frame_start_idx + 8
        #print(f"Access Address: {bit_ary[acc_addr_idx:acc_addr_idx+self.ACC_ADDR_LEN]}")
        self.message_port_pub(pmt.string_to_symbol("mac out"), pmt.intern("test"))

        pass

    def general_work(self, input_items, output_items):
        in0 = input_items[0]
        self.parse_demod_gmsk(in0)

        print(f"{len(in0)}, {type(len(in0))}")
        self.consume(0, len(in0))

        return False


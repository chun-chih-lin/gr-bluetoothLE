#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2023 gr-bluetoothLE author.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#
import sys

import numpy as np
from gnuradio import gr

import pmt
class packet_sink(gr.basic_block):
    """
    docstring for block packet_sink
    """
    def __init__(self):
        gr.basic_block.__init__(self,
            name="packet_sink",
            in_sig=[np.float32],
            out_sig=None)

        self.PREAMBLE_BYTE = 0x556B7D9171   # The target detected preamble and adv address
        self.PREAMBLE_MASK = 0xFFFFFFFFFF
        self.HEADER_MASK = 0xFFFF
        self.PDU_LEN_MASK = 0xFF
        self.HEADER_LEN = 16
        
        self.reset()

        self.message_port_register_out(pmt.string_to_symbol("out"))

    # def forecast(self, noutput_items, ninputs):
        # ninput_items_required = [noutput_items] * ninputs
        # return ninput_items_required

    def reset(self):
        self.curr_statue = 0        # 0: Searching, 1: Get Header Info, 2: Get PDU
        self.preamble_window = 0    # The current detecting window for the preamble and adv address
        self.header_info = 0        # The Header info of the current packet
        self.d_header_len = 0       # The bit of collected Header
        self.pdu_len = 0            # The Length of PDU of the current packet
        self.d_copied_pdu = 0       # The Length of the copied PDU
        self.copied_pdu = 0         # The PDU of the current packet
        self.pdu_byte_cnt = 0       # Counter for each byte
        self.copied_byte = 0        # A single copied bytye

    def general_work(self, input_items, output_items):
        # For this sample code, the general block is made to behave like a sync block
        try:
            in0 = input_items[0]
            _len = len(in0)
            i = 0
            while i < _len:
                if self.curr_statue == 0:
                    while i < _len:
                        self.preamble_window = self.preamble_window << 1
                        if in0[i]:
                            self.preamble_window |= 1
                        i += 1
                        self.preamble_window &= self.PREAMBLE_MASK
    
                        if self.preamble_window == self.PREAMBLE_BYTE:
                            # We have detect the preamble and adv_address, go to get header
                            self.curr_statue = 1
                            break
                elif self.curr_statue == 1:
                    while i < _len:
                        self.header_info = self.header_info << 1
                        if in0[i]:
                            self.header_info |= 1
                        i += 1
                        self.d_header_len += 1
                        if self.d_header_len == self.HEADER_LEN:
                            self.header_info &= self.HEADER_MASK
                            self.pdu_len = self.header_info & self.PDU_LEN_MASK
                            self.pdu_len = int('{:08b}'.format(self.pdu_len)[::-1], 2)
                            self.curr_statue = 2
                            break
                else:
                    while i < _len:
                        self.copied_byte = self.copied_byte << 1
                        if in0[i]:
                            self.copied_byte |= 1
                        self.pdu_byte_cnt += 1
                        self.pdu_byte_cnt %= 8
                        i += 1
                        self.d_copied_pdu += 1
    
                        if self.pdu_byte_cnt == 0:
                            self.copied_pdu = self.copied_pdu << 8
                            self.copied_pdu |= int('{:08b}'.format(self.copied_byte)[::-1], 2)
                            self.copied_byte = 0

                        if self.d_copied_pdu >= self.pdu_len*8:
                            self.curr_statue = 0
                            self.message_port_pub(pmt.string_to_symbol("out"), pmt.intern(format(self.copied_pdu, 'x')))
                            self.reset()
                            break

            self.consume(0, _len)
            return 0
        except Exception as exp:
            e_type, e_obj, e_tb = sys.exc_info()
            print(f"[Packet Sink] Exception: {exp}. At line {e_tb.tb_lineno}.")


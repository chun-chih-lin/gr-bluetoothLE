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
        self.PKT_START = np.concatenate((self.PREAMBLE, self.ACC_ADDR))
        self.PKT_MASK = np.ones((self.PKT_START.shape))
        self.ACC_ADDR_LEN = 32

        self.MIN_PDU = 7
        self.MAX_PDU = 37

        # 0: Searching for Preamble and Advertising Address
        # 1: Found the Preamble and Advertising, gathering PDU info
        self.STATE = 0

        self.message_port_register_out(pmt.string_to_symbol("mac out"))

    # ==========================================================

    def get_preamble(self):
        return np.array([0, 1, 0, 1, 0, 1, 0, 1], dtype=int)

    def get_access_address(self):
        return np.array([0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 1, 1, 0, 0, 0, 1], dtype=int)

    # ==========================================================

    def bits_ary_to_dec(self, bits):
        o = 0
        for b in range(len(bits)-1, -1, -1):
            o = o + bits[b]*pow(2, b)
        return o

    def get_pdu_length(self, bits):
        pdu_length = bits[8:]
        return int(self.bits_ary_to_dec(pdu_length))

    def bit2hex(self, bits, stage=""):
        try:
            # print(f"bits: {bits}")
            bits = bits[::-1]
            bit_1 = ''.join(map(str, bits[0:4]))
            bit_2 = ''.join(map(str, bits[4:8]))
    
            hex_1 = format(int(bit_1, 2), 'x')
            hex_2 = format(int(bit_2, 2), 'x')
            return hex_1 + hex_2
        except Exception as exp:
            print(f"[bit2hex] Stage: {stage}, {exp}")
            print(f"bits: {bits}")
            return None

    def pdu_to_hex(self, bits, pdu_length):
        _len = len(bits)
        msg_str = ""
        adv_addr = ""
        print(f"Overall PDU bits: \n{bits}\n {len(bits)}, {pdu_length}")
        # for k in range(9, -1, -1):
        for k in range(10):
            byte = bits[8*k:8*(k+1)]
            append_str = self.bit2hex(byte, "adv_addr")
            if append_str is None:
                return None, None
            adv_addr = adv_addr + append_str

        for k in range(10, int(_len/8)):
            byte = bits[8*k:8*(k+1)]
            append_str = self.bit2hex(byte, "msg")
            if sppend_str is None:
                return None, None
            print(f"k: {k}, append_str: {append_str}")
            msg_str = msg_str + append_str
        print("-------------")
        return adv_addr, msg_str

    # ==========================================================
    def reset(self):
        self.STATE = 0
        self.pdu_start = None
        self.pdu_length = None
        self.n_pdu_copy = None
        self.pdu = ""

    def copy_pdu(self, msg_start_idx, pdu_length):
        self.STATE = 1
        self.pdu_start = msg_start_idx
        self.pdu_length = pdu_length
        self.n_copied = 0
        self.n_byte = 0
        self.byte_bit = [0, 0, 0, 0, 0, 0, 0, 0]
        self.pdu = ""

    # ==========================================================
    def decode_mac(self, phy_bits):
        phy_bits = list(map(int, phy_bits))
        i = 0
        while i < len(phy_bits):
            if self.STATE == 0:
                # Searching
                preamble_convole_ret = np.convolve(phy_bits, self.PKT_START[::-1])
                mask_convole_ret = np.convolve(phy_bits, self.PKT_MASK)
                find_start = np.argwhere(preamble_convole_ret == 22)
                if len(find_start) > 0:
                    mask_start = np.argwhere(mask_convole_ret == 22)
                    frame_start_idx = np.intersect1d(find_start, mask_start)[0] - 40 + 1
                    # acc_address_idx = frame_start_idx + 8
                    header_idx = frame_start_idx + 40
                    msg_start_idx = header_idx + 16
                    pdu_length = self.get_pdu_length(phy_bits[header_idx:header_idx+16])
                    if self.MIN_PDU < pdu_length < self.MAX_PDU:
                        self.copy_pdu(msg_start_idx, pdu_length)
                        i += msg_start_idx
                    else:
                        # The pdu length is too short or too long
                        self.reset()
                        return
                else:
                    # Nothing in this stream
                    self.reset()
                    return
            else:
                # Copying PDU
                while i < len(phy_bits):
                    self.byte_bit[self.n_byte] = phy_bits[i]
                    self.n_byte = (self.n_byte + 1) % 8
                    i += 1
                    if self.n_byte == 0:
                        byte_str = self.bit2hex(self.byte_bit)
                        self.pdu += byte_str
                        self.n_copied += 1
                        if self.n_copied >= self.pdu_length:
                            print(f"self.pdu: {self.pdu}")
                            self.reset()

                    # acc_address = phy_bits[acc_address_idx:acc_address_idx+32]
                    # ttl_pdu = phy_bits[msg_start_idx:msg_start_idx+pdu_length*8]
                    # adv_addr, msg_str = self.pdu_to_hex(ttl_pdu, pdu_length)
                    # if adv_addr is not None and msg_str is not None:
                    #     # print(f"preamble: {phy_bits[frame_start_idx:frame_start_idx+8]}")
                    #     # print(f"access_addr: {phy_bits[acc_address_idx:acc_address_idx+32]}")
                    #     print(f"adv_addr: {adv_addr}, msg_str: {msg_str}")
                    #     self.message_port_pub(pmt.string_to_symbol("mac out"), pmt.intern("test"))

    # ==========================================================

    def forecast(self, noutput_items, ninputs):
        ninput_items_required = [noutput_items] * ninputs
        return ninput_items_required

    def general_work(self, input_items, output_items):
        in0 = input_items[0]
        try:
            self.decode_mac(in0)
            self.consume(0, len(in0))
            return 0
        except Exception as exp:
            self.consume(0, len(in0))
            return 0


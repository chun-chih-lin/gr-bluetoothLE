#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2023 gr-bluetoothLE author.
#
# This is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3, or (at your option)
# any later version.
#
# This software is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this software; see the file COPYING.  If not, write to
# the Free Software Foundation, Inc., 51 Franklin Street,
# Boston, MA 02110-1301, USA.
#


import numpy as np
import scipy
from scipy import special
from scipy import signal
import pmt
import json
from gnuradio import gr

pdu_message = ""

class ble_rf_sig_gen(gr.basic_block):
    def __init__(self):
        gr.basic_block.__init__(self,
            name="ble_rf_sig_gen",
            in_sig=None,
            out_sig=[np.complex64])

        # Initialization
        self.POLY_INIT = 0x555555
        self.CRC_LEN = 24
        self.POLY_IDX = [1, 3, 4, 6, 9, 10]

        self.TX_ADDR = '1'
        self.RX_ADDR = '0'
        self.PDU_TYPE_CODE = '0000'

        self.PREAMBLE = self.get_preamble()
        self.ACC_ADDR = self.get_access_address()
        self.G_FILTER = self.get_gaussian_filter()

        # 
        self.message_port_register_in(pmt.string_to_symbol("pdu in"))
        self.set_msg_handler(pmt.string_to_symbol("pdu in"), self.pdu_in)
        self.message_port_register_out(pmt.string_to_symbol("tx out"))

        self.waveform = None

    # ==========================================================
    def crc24(self, data):
        # poly = 16778843
        # poly_init = 0x555555
        data_int = int(data, 2)
        ori_data_len = len(data)
        # crc_len = 24
        # plot_idx = [1, 3, 4, 6, 9, 10]
        
        crc = self.POLY_INIT
        for i in range(ori_data_len-1, 0-1, -1):
            cur_bit = data_int >> i & 1
            msb = crc >> (self.CRC_LEN - 1)
            xor_ret = cur_bit^msb
            crc = crc << 1 | xor_ret
            if xor_ret & 0x1:
                for idx in self.POLY_IDX:
                    crc ^= 1 << idx
            crc = crc & 0xFFFFFF
        crc_append = data_int << 24 | crc
        return crc_append, crc

    def hex_to_bits(self, hex_str, bit_len=4):
        return format(int(hex_str, 16), 'b').zfill(bit_len)

    def is_hex(self, msg):
        try:
            int(msg, 16)
            return True
        except ValueError:
            return False

    # ==========================================================
    # Generating packet details
    def generate_payload(self, adv_address, message_bytes):
        def adv_address_to_bits(hex_str):
            output_bits = ""
            for hex_seg in hex_str:
                bit_seg = format(int(hex_seg, 16), 'b').zfill(4)
                output_bits = output_bits + bit_seg
            return output_bits[::-1]

        def pdu_data_to_bits(hex_str):
            output_bits = ""
            for i in range(int(len(hex_str)/2)):
                hex_odd = hex_str[2*i]
                hex_even = hex_str[2*i+1]
                combine = self.hex_to_bits(hex_odd) + self.hex_to_bits(hex_even)
                output_bits = f"{output_bits}{combine[::-1]}"
            return output_bits

        adv_address_bits = adv_address_to_bits(adv_address)
        message_bytes_bits = pdu_data_to_bits(message_bytes)

        payload_bits = f"{adv_address_bits}{message_bytes_bits}"
        payload_len = int(len(payload_bits)/8)
        return payload_bits, payload_len

    def generate_header(self, payload_len):
        # tx_address, rx_address, pduTypeCode = self.generate_header_fields()
        rfu = '0'
        channel_selection = '0'
        pdu_length = bin(payload_len).replace("0b", "").zfill(8)
        return f"{self.PDU_TYPE_CODE}{rfu}{channel_selection}{self.TX_ADDR}{self.RX_ADDR}{pdu_length[::-1]}"

    # def generate_header_fields(self):
    #     tx_address = '1'
    #     rx_address = '0'
    #     pduTypeCode = '0000'
    #     return tx_address, rx_address, pduTypeCode

    # ==========================================================
    # BLE packet transmission sample generation
    def get_preamble(self):
        return [0, 1, 0, 1, 0, 1, 0, 1]

    def get_access_address(self):
        return [0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 1, 1, 0, 0, 0, 1]

    def generate_phy_frame(self, preamble_bits, access_addr_bits, pdu_bits):
        return preamble_bits + access_addr_bits + pdu_bits

    def get_gaussian_filter(self, bandwidthBitPeriodProduct=0.5, samplePerSymbol=8):
        time_stamp = np.arange(-1, 1, 1/samplePerSymbol)
        alpha = 2*np.pi*bandwidthBitPeriodProduct/np.sqrt(np.log(2))
        gauss_filter = np.array([self.qfunc(alpha*(2*t - bandwidthBitPeriodProduct)) - self.qfunc(alpha*(2*t + bandwidthBitPeriodProduct)) for t in time_stamp])
        K = np.pi/2/np.sum(gauss_filter)/(2*bandwidthBitPeriodProduct)
        return gauss_filter*K

    def bit_to_nrz(self, bits):
        return np.array([1 if b > 0 else -1 for b in bits])

    def upsample_bits(self, bits, upsample_v=16):
        upsampled_bits = np.zeros((bits.shape[0]*upsample_v, ))
        for i, v in enumerate(bits):
            upsampled_bits[i*upsample_v] = v
        return upsampled_bits

    def bit_to_array(self, bit_data, ary_len):
        return [1 if bit_data>>(i-1)&0x1 == 1 else 0 for i in range(ary_len, 0, -1)]

    # -----------------------------------
    # Modulation
    def GMSK_Mod(self, bitArray, sps=8, modIndex=17, pulseLen=1):
        # gauss_filter = self.get_gaussian_filter(bandwidthBitPeriodProduct=0.5, samplePerSymbol=8)
        nrz_bits = self.bit_to_nrz(bitArray)

        odd_bits = self.upsample_bits(nrz_bits[0::2], upsample_v=sps*2)
        even_bits = self.upsample_bits(nrz_bits[1::2], upsample_v=sps*2)

        g_filter_odd = np.concatenate((signal.convolve(self.G_FILTER, odd_bits), np.zeros((sps, ))))
        g_filter_even = np.concatenate((np.zeros((sps, )), signal.convolve(self.G_FILTER, even_bits)))

        b_t = g_filter_odd + g_filter_even
        c_t = np.array([np.sum(b_t[i:]) for i, v in enumerate(b_t)])

        i_sig = [np.cos(s) for s in c_t]
        q_sig = [-np.sin(s) for s in c_t]
        return np.array([x+1j*y for x, y in zip(i_sig, q_sig)]), i_sig, q_sig
        
    def qfunc(self, x):
        return 0.5-0.5*special.erf(x/np.sqrt(2))

    # -----------------------------------
    def pdu_in(self, pdu):
        global pdu_message
        # print(f"pdu_in pdu: {pdu}, {type(pdu)}")
        if pmt.is_pair(pdu):
            pdu_message = pmt.to_python(pmt.car(pdu))
        elif pmt.is_symbol(pdu):
            pdu_message = pmt.symbol_to_string(pdu)
        else:
            return
        # print(f"pdu_message = {pdu_message}")
        if self.is_hex(pdu_message):
            # print("The input is valid")
            pdu_message = "5513e6c5f16a54dc"
            adv_address = '1234567890AB'
            payload_bits, payload_len = self.generate_payload(adv_address, pdu_message)
            header = self.generate_header(payload_len)
            ttl_pdu = f"{header}{payload_bits}"
            ttl_pdu_bytes = list(int(ttl_pdu, 2).to_bytes(len(ttl_pdu) // 8, 'big'))
            ttl_pdu_crc, crc = self.crc24(ttl_pdu)
            ttl_pdu_crc_ary = self.bit_to_array(ttl_pdu_crc, len(ttl_pdu)+self.CRC_LEN)

            phy_bits = self.generate_phy_frame(self.get_preamble(), self.get_access_address(), ttl_pdu_crc_ary)
            waveform, i_v, q_v = self.GMSK_Mod(phy_bits)
            
            self.waveform = waveform
        else:
            pdu_message = ""
            print("The input is invalid. Not hex.")

    def forecast(self, noutput_items, ninput_items_required):
        #setup size of input_items[i] for work call
        for i in range(len(ninput_items_required)):
            ninput_items_required[i] = noutput_items

    def general_work(self, input_items, output_items):
        global pdu_message
        _len = len(pdu_message)
        if (_len > 0):
            if self.waveform is not None:
                # print(f"len(output_items[0]: {len(output_items[0])})")
                # print(f"len(self.waveform): {len(self.waveform)}")
                # output_items[0][:] = np.zeros((1, len(output_items[0][:])), dtype=np.complex64)
                output_items[0][0:len(self.waveform)] = self.waveform
                # output_len = len(self.waveform)
                pdu_message = ""
                self.waveform = None
                return len(output_items[0])
        output_items[0][:] = np.zeros((1, len(output_items[0][:])), dtype=np.complex64)
        return len(output_items[0])


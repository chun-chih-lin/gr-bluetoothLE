#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2023 gr-bluetoothLE author.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#


import numpy as np
from gnuradio import gr
import scipy
from scipy import special
from scipy import signal
import pmt

class ble_sync(gr.basic_block):
    """
    docstring for block ble_sync
    """
    def __init__(self, sps, threshold):
        gr.basic_block.__init__(self,
            name="ble_sync",
            in_sig=[np.complex64],
            out_sig=[np.complex64])

        self.sps = sps
        self.threshold = threshold

        # Initialization
        self.POLY_INIT = 0x555555
        self.CRC_LEN = 24
        self.POLY_IDX = [1, 3, 4, 6, 9, 10]

        self.TX_ADDR = '1'
        self.RX_ADDR = '0'
        self.PDU_TYPE_CODE = '0000'

        self.PREAMBLE = self.get_preamble()
        self.ACC_ADDR = self.get_access_address()
        self.G_FILTER = self.get_gaussian_filter(samplePerSymbol=self.sps)

        self.PREAMBLE_WAVE = self.GMSK_Mod(self.PREAMBLE + self.ACC_ADDR)
        self.REF_PREAMBLE_WAVE = np.conjugate(self.PREAMBLE_WAVE[::-1])
        self.LEN_PREAMBLE_WAVE = len(self.REF_PREAMBLE_WAVE)
        self.is_searching = 1  # 1: SEARCH, 0: COPY

        self.init_debug = 1

        self.message_port_register_in(pmt.string_to_symbol("threshold"))
        self.set_msg_handler(pmt.string_to_symbol("threshold"), self.set_threshold)

    def set_threshold(self, threshold):
        try:
            if pmt.is_pair(threshold):
                new_threshold = pmt.cdr(threshold)
            else:
                return
            self.threshold = int(pmt.to_python(new_threshold))
        except Exception as exp:
            print(f"The input can't be set to threshold. {exp}")

    # ==========================================================
    # BLE packet transmission sample generation
    def get_preamble(self):
        return [0, 1, 0, 1, 0, 1, 0, 1]

    def get_access_address(self):
        return [0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 1, 1, 0, 0, 0, 1]

    def bit_to_nrz(self, bits):
        return np.array([1 if b > 0 else -1 for b in bits])

    def upsample_bits(self, bits, upsample_v=16):
        upsampled_bits = np.zeros((bits.shape[0]*upsample_v, ))
        for i, v in enumerate(bits):
            upsampled_bits[i*upsample_v] = v
        return upsampled_bits

    def get_gaussian_filter(self, bandwidthBitPeriodProduct=0.5, samplePerSymbol=8):
        time_stamp = np.arange(-1, 1+1/samplePerSymbol, 1/samplePerSymbol)
        alpha = 2*np.pi*bandwidthBitPeriodProduct/np.sqrt(np.log(2))
        gauss_filter = np.array([self.qfunc(alpha*(2*t - bandwidthBitPeriodProduct)) - self.qfunc(alpha*(2*t + bandwidthBitPeriodProduct)) for t in time_stamp])
        K = np.pi/2/np.sum(gauss_filter)/(2*bandwidthBitPeriodProduct)
        return gauss_filter*K

    # -----------------------------------
    # Modulation
    def GMSK_Mod(self, bitArray, sps=8, modIndex=17, pulseLen=1):
        nrz_bits = self.bit_to_nrz(bitArray)

        odd_bits = self.upsample_bits(nrz_bits[0::2], upsample_v=sps*2)
        even_bits = self.upsample_bits(nrz_bits[1::2], upsample_v=sps*2)

        g_filter_odd = np.concatenate((signal.convolve(self.G_FILTER, odd_bits), np.zeros((sps, ))))
        g_filter_even = np.concatenate((np.zeros((sps, )), signal.convolve(self.G_FILTER, even_bits)))

        b_t = g_filter_odd + g_filter_even
        c_t = np.array([np.sum(b_t[i:]) for i, v in enumerate(b_t)])

        i_sig = [np.cos(s) for s in c_t]
        q_sig = [-np.sin(s) for s in c_t]
        return np.array([x+1j*y for x, y in zip(i_sig, q_sig)])
        
    def qfunc(self, x):
        return 0.5-0.5*special.erf(x/np.sqrt(2))

    # -----------------------------------
    def remove_dc(self, x):
        return x - np.mean(x)

    def lfilter(self, b_ary, x_ary):
        ret = np.zeros((len(b_ary), ), dtype=complex)
        for k, _ in enumerate(ret):
            ret[k] = np.sum([b_ary[m]*x_ary[k-m] for m in range(k+1)])
        return ret

    # ==========================================================
    def forecast(self, noutput_items, ninputs):
        ninput_items_required = [noutput_items] * ninputs
        return ninput_items_required

    def general_work(self, input_items, output_items):
        # For this sample code, the general block is made to behave like a sync block
        ninput_items = min([len(items) for items in input_items])
        noutput_items = min(len(output_items[0]), ninput_items)

        in0 = self.remove_dc(input_items[0])
        out = output_items[0]

        i = 0
        o = 0

        if self.is_searching:
            # Searching for the start of the packet

            # y_lfilter = signal.lfilter(self.REF_PREAMBLE_WAVE, 1, in0)
<<<<<<< HEAD
=======
            y_lfilter = self.lfilter(self.REF_PREAMBLE_WAVE, in0)
>>>>>>> bc511e3903f021dec003b0177d8a4c7c3d6cbf55
            i = 1500
            # y_lfilter_abs = np.abs(y_lfilter)
            # for time_offset, filter_v in enumerate(y_lfilter_abs):
            #     if filter_v > self.threshold:
            #         self.is_searching = 0
            #         break
            #     i += 1
            # if i < 1500:
            #     self.init_debug = 0
            #     print(f"i: {i}")
        else:
            # Got the start of the packet, copy the rest as output.
            while i < ninput_items and o < noutput_items:
                out[o] = in0[i]
                i += 1
                o += 1
            self.is_searching = 1
        self.consume(0, i)
        return o

        # if self.is_searching:
        #     # Searching for the start of the packet
        #     searching_len = ninput_items - self.LEN_PREAMBLE_WAVE
        #     if searching_len >= 0:
        #         y_lfilter = signal.lfilter(self.REF_PREAMBLE_WAVE, 1, in0)
        #         y_lfilter_abs = np.abs(y_lfilter)
        #         for time_offset, filter_v in enumerate(y_lfilter_abs):
        #             if filter_v > self.threshold:
        #                 self.is_searching = 0
        #                 self.consume(0, time_offset+1)
        #                 return 0
        #         self.consume(0, len(in0))
        #     else:
        #         self.consume(0, ninput_items)
        #     return 0
        # else:
        #     # Got the start of the packet, copy the rest as output.
        #     packet_sample = min([noutput_items, 1500])
        
        #     out[:packet_sample] = in0[:packet_sample]
        #     self.is_searching = 1

        #     self.consume(0, packet_sample)
        #     return packet_sample
        # print("ERROR Should not be here!!!")
        # return 0


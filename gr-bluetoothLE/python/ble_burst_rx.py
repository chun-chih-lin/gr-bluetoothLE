#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""
ble_burst_rx: drop-in replacement for  gmsk_demod -> char_to_float -> packet_sink.

Why: gmsk_demod uses Mueller&Muller clock recovery. A BLE packet has only an
8-bit preamble, and packet_sink needs all 40 preamble+AA bits exactly right,
so whenever a burst starts at a bad sampling phase the clock loop has not
locked yet and the packet is lost (about 1 in 2 at sps=2 in tests).

How: FM-discriminate the complex input, then try every one of the `sps`
sampling phases, look for preamble+access address (allowing `max_aa_errors`
bit errors), read the header length, and check the CRC. A BLE packet is
<= ~2 ms long, so a fixed sampling phase per packet is fine (no clock loop).

Input : complex64 at sps samples/symbol (same stream you fed gmsk_demod).
Output: message port "out", same payload format as packet_sink
        (hex string of the PDU payload, e.g. "110005").
"""
import numpy as np
import pmt
from gnuradio import gr

PRE_AA = 0x556B7D9171      # preamble 0x55 + access address, as packet_sink uses
CRC_LEN = 24


def _crc24(bits):
    """Same CRC as ble_rf_sig_gen.crc24 (bits = list/array of 0/1, on-air order)."""
    crc = 0x555555
    for b in bits:
        msb = crc >> 23
        x = int(b) ^ msb
        crc = (crc << 1) | x
        if x:
            for idx in (1, 3, 4, 6, 9, 10):
                crc ^= 1 << idx
        crc &= 0xFFFFFF
    return crc


class ble_burst_rx(gr.sync_block):
    def __init__(self, sps=2, max_aa_errors=1, check_crc=True, max_pdu_len=64):
        gr.sync_block.__init__(self, name="ble_burst_rx",
                               in_sig=[np.complex64], out_sig=None)
        self.sps = int(sps)
        self.max_err = int(max_aa_errors)
        self.check_crc = bool(check_crc)
        self.max_pdu = int(max_pdu_len)
        self.tmpl = np.array([1 if (PRE_AA >> (39 - i)) & 1 else -1 for i in range(40)], np.int32)
        self.max_pkt_bits = 40 + 16 + self.max_pdu * 8 + CRC_LEN
        self.keep = (self.max_pkt_bits + 8) * self.sps     # history kept across work() calls
        self.hist = np.zeros(0, np.float32)                 # discriminator output
        self.hist_start = 0                                 # absolute index of hist[0]
        self.last = np.complex64(0)
        self.lpf = np.ones(self.sps, np.complex64) / self.sps   # boxcar ~ 1 symbol, cuts noise before the FM discriminator
        self.lpf_tail = np.zeros(self.sps - 1, np.complex64)
        self.done_until = -1                                # abs sample index of last decoded packet end
        self.n_ok = 0
        self.n_crc_fail = 0
        self.message_port_register_out(pmt.intern("out"))

    # ------------------------------------------------------------------
    def _try_decode(self, bits, k):
        """bits: 0/1 array at one sampling phase; k: index of first header bit."""
        if k + 16 > len(bits):
            return None, True                      # need more samples
        hdr = bits[k:k + 16]
        pdu_len = int(''.join(str(b) for b in hdr[8:16][::-1]), 2)
        if pdu_len == 0 or pdu_len > self.max_pdu:
            return None, False
        end = k + 16 + pdu_len * 8 + CRC_LEN
        if end > len(bits):
            return None, True
        body = bits[k:k + 16 + pdu_len * 8]
        if self.check_crc:
            rx_crc = int(''.join(str(b) for b in bits[k + 16 + pdu_len * 8:end]), 2)
            if _crc24(body) != rx_crc:
                return None, False
        val = 0
        pl = bits[k + 16:k + 16 + pdu_len * 8]
        for i in range(pdu_len):
            byte = pl[8 * i:8 * i + 8][::-1]
            val = (val << 8) | int(''.join(str(b) for b in byte), 2)
        return (format(val, '0%dx' % (2 * pdu_len)), end), False

    def work(self, input_items, output_items):
        n = len(input_items[0])
        xin = np.concatenate((self.lpf_tail, input_items[0]))
        x = np.convolve(xin, self.lpf, mode='valid').astype(np.complex64)
        if self.sps > 1:
            self.lpf_tail = xin[-(self.sps - 1):]
        prev = np.concatenate(([self.last], x[:-1]))
        d = np.angle(x * np.conj(prev)).astype(np.float32)
        self.last = x[-1]
        buf = np.concatenate((self.hist, d))
        base = self.hist_start
        sps = self.sps
        found = []                                   # (abs_start, phase, k)
        for p in range(sps):
            s = buf[p::sps]
            if len(s) < 40:
                continue
            nrz = np.where(s > 0, 1, -1).astype(np.int32)
            corr = np.correlate(nrz, self.tmpl, mode='valid')
            for j in np.nonzero(corr >= 40 - 2 * self.max_err)[0]:
                found.append((base + p + j * sps, p, int(j) + 40, int(corr[j])))
        # earliest first; among same packet prefer best correlation
        found.sort(key=lambda t: (t[0] // (4 * sps), -t[3]))
        need_more_from = None
        for abs_start, p, k, _c in found:
            if abs_start <= self.done_until:
                continue
            bits = (buf[p::sps] > 0).astype(np.uint8)
            res, incomplete = self._try_decode(bits, k)
            if incomplete:
                need_more_from = abs_start if need_more_from is None else min(need_more_from, abs_start)
                continue
            if res is None:
                self.n_crc_fail += 1
                continue
            payload, end_bit = res
            self.done_until = base + p + end_bit * sps
            self.n_ok += 1
            self.message_port_pub(pmt.intern("out"), pmt.intern(payload))
        # keep tail (or from an incomplete packet) for next call
        keep_from = len(buf) - self.keep
        if need_more_from is not None:
            keep_from = min(keep_from, need_more_from - base - sps)
        keep_from = max(0, keep_from)
        keep_from -= keep_from % sps                 # keep phase alignment of buf[p::sps]
        self.hist = buf[keep_from:]
        self.hist_start = base + keep_from
        return n

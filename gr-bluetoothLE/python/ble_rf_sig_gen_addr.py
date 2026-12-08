#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""
ble_rf_sig_gen_addr: ble_rf_sig_gen_safe with source/destination addressing.

PDU payload layout (all hex, sent in this byte order):
    [ src : src_len bytes ][ dst : dst_len bytes ][ data : rest ]
e.g. src "a1", dst "01", data "0005"  ->  payload "a1010005"

Message in ("pdu in"), as a string, any of:
    "a1:01:0005"   src:dst:data
    "01:0005"      dst:data      (src = default_src)
    "0005"         data          (src = default_src, dst = default_dst)
The receiver keeps working as before: the packet id is still the last 4 hex chars.
"""
import numpy as np
import pmt
from .ble_rf_sig_gen_safe import ble_rf_sig_gen_safe


def _hex_bytes_to_bits(hex_str):
    """BLE sends each byte LSB first (same as ble_rf_sig_gen.generate_payload)."""
    out = ""
    for i in range(len(hex_str) // 2):
        out += format(int(hex_str[2 * i:2 * i + 2], 16), '08b')[::-1]
    return out


class ble_rf_sig_gen_addr(ble_rf_sig_gen_safe):
    def __init__(self, sps, default_src="a1", default_dst="ff", src_len=1, dst_len=1):
        ble_rf_sig_gen_safe.__init__(self, sps, "11")
        self.src_len, self.dst_len = int(src_len), int(dst_len)
        self.set_default_src(default_src)
        self.set_default_dst(default_dst)

    # GRC callbacks, so they can be changed while the graph runs
    def set_default_src(self, v):
        self.default_src = self._norm(v, self.src_len)

    def set_default_dst(self, v):
        self.default_dst = self._norm(v, self.dst_len)

    @staticmethod
    def _norm(v, nbytes):
        v = str(v).lower().replace("0x", "")
        int(v, 16)                                  # raises if not hex
        return v.zfill(2 * nbytes)[-2 * nbytes:]

    def build_payload(self, text):
        parts = text.strip().split(":")
        if len(parts) == 3:
            src, dst, data = parts
        elif len(parts) == 2:
            src, (dst, data) = self.default_src, parts
        else:
            src, dst, data = self.default_src, self.default_dst, parts[0]
        src, dst = self._norm(src, self.src_len), self._norm(dst, self.dst_len)
        data = data.lower().replace("0x", "")
        if len(data) % 2:
            data = "0" + data
        int(data, 16)
        return src + dst + data

    def pdu_in(self, pdu):
        try:
            if pmt.is_symbol(pdu):
                text = pmt.symbol_to_string(pdu)
            elif pmt.is_pair(pdu):
                text = str(pmt.to_python(pmt.car(pdu)))
            else:
                return
            payload_hex = self.build_payload(text)
        except ValueError:
            print(f"[BLE Sig Gen Addr] bad message (want src:dst:data in hex): {pdu}")
            return
        payload_bits = _hex_bytes_to_bits(payload_hex)
        header = self.generate_header(len(payload_hex) // 2)
        ttl_pdu = f"{header}{payload_bits}"
        ttl_pdu_crc, _crc = self.crc24(ttl_pdu)
        bits = self.bit_to_array(ttl_pdu_crc, len(ttl_pdu) + self.CRC_LEN)
        phy = self.generate_phy_frame(self.get_preamble(), self.get_access_address(), bits)
        g = np.zeros(self.GUARD, np.complex64)
        burst = np.concatenate([g, np.asarray(self.GMSK_Mod(phy), np.complex64), g])
        with self._lock:
            self._q.append(burst)

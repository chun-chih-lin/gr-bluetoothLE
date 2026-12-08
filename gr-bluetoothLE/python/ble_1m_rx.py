#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""
ble_1m_rx: receiver for real BLE LE 1M advertising packets (e.g. a TI CC2652RB
sending with SmartRF "BLE, 1 Mbps, LE 1M" / "BT4" settings), for PlutoSDR or
any complex source tuned to one BLE channel.

    Pluto Source (fc = channel freq, fs = 2 Msps) -> ble_1m_rx -> messages

What it does that ble_burst_rx does not:
  * frequency-offset tolerant: detection uses a mean-removed soft correlation
    with preamble + access address, then the slicing threshold is set from the
    preamble/AA of that packet (removes CC2652RB + Pluto crystal offset,
    tested to +-200 kHz)
  * dewhitening (channel-dependent LFSR, BLE Core spec Vol 6 Part B 3.2)
  * standard BLE CRC-24 (poly 0x65B, init 0x555555 for advertising)
  * parses the PDU header, AdvA and AD structures; reports RSSI and CFO

Ports:
  "out"  : symbol, payload hex in air byte order (AdvA bytes then AdvData),
           the same kind of string the earlier blocks produce, so
           ble_addr_filter / ble_redis_queue_sink work unchanged
  "info" : symbol, JSON with everything parsed:
           {"t", "ch", "pdu_type", "pdu_type_name", "txadd", "adv_addr",
            "payload", "adv_data", "ad": [[type, hex], ...], "len",
            "rssi_dbfs", "cfo_hz", "crc_ok"}

Parameters:
  samp_rate     must be an integer multiple of 1e6 (2e6 recommended)
  channel       BLE channel index used for dewhitening (37 = 2402 MHz,
                38 = 2426 MHz, 39 = 2480 MHz; data ch 0..36 also work)
  rf_freq       if > 0 (Hz), overrides channel: the channel index is derived
                from the frequency, e.g. 2440e6 -> channel 17
  whitening_init  -1: standard (from the channel index); 0: whitening off;
                other: 7-bit LFSR init as in TI's rfc whitening.init
                (0x40 | channel for the standard sequence)
  auto_whitening  if a packet's CRC fails with the configured whitening, try
                all 64 channel inits and "off"; on the first CRC pass, lock to
                it and print which one (handy if the firmware's channel /
                whitening setting is unknown)
  access_address 0x8E89BED6 for advertising
  crc_init      0x555555 for advertising
  check_crc     drop packets with a bad CRC (recommended True)
  max_aa_errors bit errors allowed in preamble+AA (default 1)
"""
import json
import time

import numpy as np
import pmt
from gnuradio import gr

PDU_TYPES = {0: "ADV_IND", 1: "ADV_DIRECT_IND", 2: "ADV_NONCONN_IND", 3: "SCAN_REQ",
             4: "SCAN_RSP", 5: "CONNECT_IND", 6: "ADV_SCAN_IND", 7: "ADV_EXT_IND"}


def _rev8(x):
    return int(f"{x:08b}"[::-1], 2)


def freq_to_channel(freq_hz):
    """BLE channel index for a centre frequency (2402..2480 MHz, 2 MHz raster)."""
    mhz = int(round(freq_hz / 1e6))
    if mhz == 2402:
        return 37
    if mhz == 2426:
        return 38
    if mhz == 2480:
        return 39
    if 2404 <= mhz <= 2424 and mhz % 2 == 0:
        return (mhz - 2404) // 2
    if 2428 <= mhz <= 2478 and mhz % 2 == 0:
        return (mhz - 2406) // 2
    raise ValueError(f"{freq_hz/1e6} MHz is not a BLE channel centre frequency")


def whitening_bits(channel, nbits, init7=None):
    """Whitening sequence bits (LSB-first per byte), same as the Nordic/TI LFSR.
    init7: 7-bit LFSR init as TI's whitening.init (0x40 | channel = standard);
    0 = whitening off; None = standard for `channel`."""
    if init7 is None:
        init7 = 0x40 | (channel & 0x3F)
    if init7 == 0:
        return np.zeros(nbits, np.uint8)
    lfsr = _rev8(init7 & 0x3F) | (2 if init7 & 0x40 else 0)
    out = np.zeros(nbits, np.uint8)
    for i in range(nbits):
        if lfsr & 0x80:
            lfsr ^= 0x11
            out[i] = 1
        lfsr = (lfsr << 1) & 0xFF
    return out


def ble_crc(pdu_bytes, init=0x555555):
    """BLE CRC-24, returned as the 3 bytes in air order (matches scapy BTLE.compute_crc)."""
    state = (_rev8(init & 0xFF)) | (_rev8((init >> 8) & 0xFF) << 8) | (_rev8((init >> 16) & 0xFF) << 16)
    for b in pdu_bytes:
        for _ in range(8):
            nb = (state ^ b) & 1
            b >>= 1
            state >>= 1
            if nb:
                state |= 1 << 23
                state ^= 0x5A6000
    return bytes([state & 0xFF, (state >> 8) & 0xFF, (state >> 16) & 0xFF])


def bits_to_bytes(bits):
    """LSB-first bits -> bytes."""
    n = len(bits) // 8
    if n == 0:
        return b""
    b = np.asarray(bits[:8 * n], np.uint8).reshape(n, 8)
    return bytes((b * (1 << np.arange(8))).sum(axis=1).astype(np.uint8))


def parse_ad(data):
    out, i = [], 0
    while i < len(data):
        ln = data[i]
        if ln == 0 or i + 1 + ln > len(data):
            break
        out.append([data[i + 1], data[i + 2:i + 1 + ln].hex()])
        i += 1 + ln
    return out


class ble_1m_rx(gr.sync_block):
    def __init__(self, samp_rate=2e6, channel=37, access_address=0x8E89BED6,
                 crc_init=0x555555, check_crc=True, max_aa_errors=1, max_pdu_len=255,
                 rf_freq=0, whitening_init=-1, auto_whitening=True):
        gr.sync_block.__init__(self, name="ble_1m_rx", in_sig=[np.complex64], out_sig=None)
        sps = samp_rate / 1e6
        if abs(sps - round(sps)) > 1e-6 or round(sps) < 2:
            raise ValueError("ble_1m_rx: samp_rate must be an integer multiple of 1 MHz, >= 2 MHz")
        self.sps = int(round(sps))
        self.samp_rate = float(samp_rate)
        self.crc_init = int(crc_init)
        self.check_crc = bool(check_crc)
        self.max_err = int(max_aa_errors)
        self.max_pdu = int(max_pdu_len)
        aa = int(access_address) & 0xFFFFFFFF
        aa_bits = [(aa >> i) & 1 for i in range(32)]                  # LSB first on air
        pre = [(aa_bits[0] + i) % 2 for i in range(8)]                # alternating, first bit == AA LSB (LE 1M)
        self.sync_bits = np.array(pre + aa_bits, np.int8)
        self.tmpl = (2.0 * self.sync_bits - 1.0).astype(np.float32)
        self.L = len(self.tmpl)
        self.auto_whitening = bool(auto_whitening)
        self.whitening_init = int(whitening_init)
        self.set_channel(freq_to_channel(rf_freq) if rf_freq and rf_freq > 0 else channel)
        print(f"[BLE 1M RX] channel {self.channel}, whitening init 0x{self.init7:02x}"
              f"{' (auto-detect on CRC fail)' if self.auto_whitening else ''}")
        self.max_pkt_bits = self.L + 16 + self.max_pdu * 8 + 24
        self.keep = (self.max_pkt_bits + 16) * self.sps
        self.lpf = np.ones(self.sps, np.complex64) / self.sps
        self.lpf_tail = np.zeros(self.sps - 1, np.complex64)
        self.last = np.complex64(0)
        self.hist = np.zeros(0, np.float32)
        self.phist = np.zeros(0, np.float32)
        self.hist_start = 0
        self.done_until = -1
        self.scan_from = 0                   # abs sample index where the sync search resumes
        self.n_ok = self.n_crc_fail = 0
        self.message_port_register_out(pmt.intern("out"))
        self.message_port_register_out(pmt.intern("info"))

    def set_channel(self, ch):
        self.channel = int(ch)
        self.init7 = (0x40 | (self.channel & 0x3F)) if self.whitening_init < 0 else self.whitening_init
        self.white = whitening_bits(self.channel, 16 + 255 * 8 + 24, self.init7)

    def set_rf_freq(self, f):
        if f and f > 0:
            self.set_channel(freq_to_channel(f))

    def _try_all_whitening(self, s, k, dc):
        """CRC failed: try every whitening init; lock to the one that works."""
        n = 16 + 255 * 8 + 24
        for init7 in [0] + [0x40 | c for c in range(64)] + list(range(1, 0x40)):
            if init7 == self.init7:
                continue
            w = whitening_bits(0, n, init7)
            hdr = (s[k:k + 16] > dc).astype(np.uint8) ^ w[:16]
            length = bits_to_bytes(hdr)[1]
            if length > self.max_pdu:
                continue
            nb = 16 + 8 * length + 24
            if k + nb > len(s):
                continue
            by = bits_to_bytes((s[k:k + nb] > dc).astype(np.uint8) ^ w[:nb])
            if ble_crc(by[:2 + length], self.crc_init) == by[2 + length:]:
                self.init7, self.white = init7, w
                self.auto_whitening = False
                print(f"[BLE 1M RX] whitening auto-detected: init 0x{init7:02x}"
                      f"{' (off)' if init7 == 0 else ' (= channel %d)' % (init7 & 0x3F) if init7 & 0x40 else ''}")
                return self._decode(s, k, dc)
        return None, False

    # ------------------------------------------------------------------
    def _decode(self, s, k, dc):
        """s: soft symbols of one phase, k: index of first header bit, dc: threshold.
        Returns (result_or_None, need_more)."""
        if k + 16 > len(s):
            return None, True
        hdr = (s[k:k + 16] > dc).astype(np.uint8) ^ self.white[:16]
        hb = bits_to_bytes(hdr)
        length = hb[1]
        if length > self.max_pdu or (length == 0 and self.check_crc is False):
            if self.auto_whitening and self.check_crc:
                return self._try_all_whitening(s, k, dc)
            return None, False
        nbits = 16 + 8 * length + 24
        if k + nbits > len(s):
            return None, True
        raw = (s[k:k + nbits] > dc).astype(np.uint8) ^ self.white[:nbits]
        by = bits_to_bytes(raw)
        pdu, crc = by[:2 + length], by[2 + length:]
        crc_ok = ble_crc(pdu, self.crc_init) == crc
        if self.check_crc and not crc_ok:
            if self.auto_whitening:
                return self._try_all_whitening(s, k, dc)
            return None, False
        return (pdu, crc_ok, k + nbits), False

    def work(self, input_items, output_items):
        x0 = input_items[0]
        n = len(x0)
        xin = np.concatenate((self.lpf_tail, x0))
        x = np.convolve(xin, self.lpf, mode='valid').astype(np.complex64)
        self.lpf_tail = xin[-(self.sps - 1):]
        prev = np.concatenate(([self.last], x[:-1]))
        d = np.angle(x * np.conj(prev)).astype(np.float32)
        self.last = x[-1]
        buf = np.concatenate((self.hist, d))
        pbuf = np.concatenate((self.phist, (x0.real ** 2 + x0.imag ** 2).astype(np.float32)))
        base, sps, L = self.hist_start, self.sps, self.L

        cands = []
        # only search samples not searched before (history is kept for decoding only)
        s0 = max(0, self.scan_from - base)
        s0 -= s0 % sps
        j0 = s0 // sps
        for p in range(sps):
            s = buf[s0 + p::sps]
            if len(s) < L:
                continue
            # mean-removed normalised correlation: insensitive to frequency offset (DC)
            c = np.correlate(s, self.tmpl, mode='valid')
            cs = np.concatenate(([0.0], np.cumsum(s, dtype=np.float64)))
            cs2 = np.concatenate(([0.0], np.cumsum(s.astype(np.float64) ** 2)))
            wsum = cs[L:] - cs[:-L]
            wsq = cs2[L:] - cs2[:-L]
            mean = wsum / L
            num = c - mean * self.tmpl.sum()
            var = np.maximum(wsq - L * mean ** 2, 1e-12)
            score = num / np.sqrt(var * L)
            for j in np.nonzero(score > 0.6)[0]:
                jj = int(j) + j0
                cands.append((base + p + jj * sps, p, jj, float(score[j])))
        cands.sort(key=lambda t: (t[0] // (2 * sps), -t[3]))

        need_from = None
        for abs_start, p, j, sc in cands:
            if abs_start <= self.done_until:
                continue
            s = buf[p::sps]
            w = s[j:j + L]
            dc = 0.5 * (w[self.sync_bits == 1].mean() + w[self.sync_bits == 0].mean())
            if int(((w > dc).astype(np.int8) != self.sync_bits).sum()) > self.max_err:
                continue
            res, more = self._decode(s, j + L, dc)
            if more:
                need_from = abs_start if need_from is None else min(need_from, abs_start)
                continue
            if res is None:
                self.n_crc_fail += 1
                continue
            pdu, crc_ok, end_k = res
            i0 = abs_start - base
            i1 = p + end_k * sps
            self.done_until = base + i1
            self.n_ok += 1
            pw = float(np.mean(pbuf[i0:i1])) if i1 > i0 else 0.0
            hdr0 = pdu[0]
            payload = pdu[2:]
            info = {
                "t": time.time(), "ch": self.channel, "whitening_init": self.init7,
                "pdu_type": hdr0 & 0x0F, "pdu_type_name": PDU_TYPES.get(hdr0 & 0x0F, "?"),
                "txadd": (hdr0 >> 6) & 1, "len": len(payload),
                "adv_addr": ":".join(f"{b:02X}" for b in payload[:6][::-1]) if len(payload) >= 6 else "",
                "payload": payload.hex(), "adv_data": payload[6:].hex(),
                "ad": parse_ad(payload[6:]) if (hdr0 & 0x0F) in (0, 2, 4, 6) else [],
                "rssi_dbfs": round(10 * np.log10(pw + 1e-20), 1),
                "cfo_hz": round(float(dc) * self.samp_rate / (2 * np.pi), 0),
                "crc_ok": bool(crc_ok),
            }
            self.message_port_pub(pmt.intern("out"), pmt.intern(payload.hex()))
            self.message_port_pub(pmt.intern("info"), pmt.intern(json.dumps(info)))

        self.scan_from = base + len(buf) - (L + 1) * sps
        if need_from is not None:
            self.scan_from = min(self.scan_from, need_from)
        keep_from = len(buf) - self.keep
        if need_from is not None:
            keep_from = min(keep_from, need_from - base - sps)
        keep_from = max(0, keep_from)
        keep_from -= keep_from % sps
        self.hist = buf[keep_from:]
        self.phist = pbuf[keep_from:]
        self.hist_start = base + keep_from
        return n

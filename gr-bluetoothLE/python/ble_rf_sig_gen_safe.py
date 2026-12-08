#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""
ble_rf_sig_gen_safe: same modulator as ble_rf_sig_gen (it subclasses it),
with a safe work():
  - every incoming PDU is queued, so two PDUs that arrive between two work()
    calls are both sent (the original keeps one self.waveform and drops the older)
  - every output sample is written (zeros when idle); the original's
    "microsecond - tx_timestamp < 300" branch returns len(out) without writing,
    which emits stale buffer contents (and the microsecond counter wraps every second)
  - a burst is never split across work() calls (set_output_multiple)
  - GUARD zero samples before and after each burst
"""
import collections
import threading
import numpy as np
from .ble_rf_sig_gen import ble_rf_sig_gen


class ble_rf_sig_gen_safe(ble_rf_sig_gen):
    GUARD = 64
    MAX_BURST = 8192

    def __init__(self, sps, adv_addr):
        ble_rf_sig_gen.__init__(self, sps, adv_addr)
        self._q = collections.deque()
        self._lock = threading.Lock()
        self.set_output_multiple(self.MAX_BURST)

    def pdu_in(self, pdu):
        ble_rf_sig_gen.pdu_in(self, pdu)      # builds self.waveform, sets new_msg
        if self.new_msg:
            g = np.zeros(self.GUARD, np.complex64)
            burst = np.concatenate([g, np.asarray(self.waveform, np.complex64), g])
            with self._lock:
                self._q.append(burst)
            self.new_msg = 0

    def work(self, input_items, output_items):
        out = output_items[0]
        out[:] = 0
        n = 0
        with self._lock:
            while self._q and n + len(self._q[0]) <= len(out):
                b = self._q.popleft()
                out[n:n + len(b)] = b
                n += len(b)
        return len(out)

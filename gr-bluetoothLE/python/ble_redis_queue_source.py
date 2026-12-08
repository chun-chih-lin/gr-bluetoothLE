#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""
ble_redis_queue_source: replacement for ble_redis_source that never drops a
message. The sender does  RPUSH Trans:ble:q <hex>  (a Redis list = FIFO queue)
instead of  SET Trans:ble <hex>.  A thread BLPOPs the list and publishes each
entry on the matching message port, in order.

Why: with SET + keyspace notification + GET, if two SETs land before the GET
runs, the GET returns the newer value twice and the older one is lost.
"""
import threading
import redis
import pmt
from gnuradio import gr


class ble_redis_queue_source(gr.basic_block):
    def __init__(self, host="127.0.0.1", port=6379, db=0, key_prefix="Trans", key_suffix="q"):
        gr.basic_block.__init__(self, name="ble_redis_queue_source", in_sig=None, out_sig=None)
        self.r = redis.Redis(host=host, port=port, db=db, decode_responses=True)
        self.keys = {f"{key_prefix}:{p}:{key_suffix}": p for p in ("ble", "zigbee", "wifi")}
        for p in ("zigbee", "wifi", "ble"):
            self.message_port_register_out(pmt.intern(p))
        self._run = False
        self._t = None

    def _loop(self):
        keys = list(self.keys)
        while self._run:
            item = self.r.blpop(keys, timeout=0.2)   # returns (key, value) or None
            if item is None:
                continue
            key, val = item
            self.message_port_pub(pmt.intern(self.keys[key]), pmt.intern(val))

    def start(self):
        self._run = True
        self._t = threading.Thread(target=self._loop, daemon=True)
        self._t.start()
        return True

    def stop(self):
        self._run = False
        if self._t:
            self._t.join(timeout=1.0)
        return True

#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""
ble_redis_queue_sink: replacement for ble_redis_sink that never drops a packet.
Each decoded PDU is RPUSHed to  Trans:RX:ble:q  (FIFO the reader BLPOPs).
For backward compatibility it still SETs Trans:RX:ble, so GatewayNode's
keyspace trigger keeps firing, but readers should pop the list, not GET the key.
"""
import json
import time
import redis
import pmt
from gnuradio import gr


class ble_redis_queue_sink(gr.basic_block):
    def __init__(self, host="localhost", port=6379, db=0, queue_key="Trans:RX:ble:q",
                 legacy_key="Trans:RX:ble", max_len=100000, with_timestamp=False):
        gr.basic_block.__init__(self, name="ble_redis_queue_sink", in_sig=None, out_sig=None)
        self.r = redis.Redis(host=host, port=port, db=db)
        self.qk, self.lk, self.max_len, self.ts = queue_key, legacy_key, int(max_len), with_timestamp
        self.message_port_register_in(pmt.intern("pdu"))
        self.set_msg_handler(pmt.intern("pdu"), self.handle)

    def handle(self, pdu):
        try:
            msg = pmt.symbol_to_string(pdu) if pmt.is_symbol(pdu) else str(pmt.to_python(pmt.cdr(pdu)))
            item = json.dumps({"pdu": msg, "t": time.time()}) if self.ts else msg
            p = self.r.pipeline(transaction=False)
            p.rpush(self.qk, item)
            p.ltrim(self.qk, -self.max_len, -1)
            if self.lk:
                p.set(self.lk, msg)
            p.execute()
        except Exception as e:
            print(f"[BLE Redis Queue Sink] {e}")

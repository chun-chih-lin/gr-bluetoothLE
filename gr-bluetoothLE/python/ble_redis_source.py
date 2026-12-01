#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2026 gr-bluetoothLE author.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import redis
import pmt
import threading
import sys
import numpy
from gnuradio import gr

class ble_redis_source(gr.sync_block):
    """
    docstring for block ble_redis_source
    """
    def __init__(self):
        gr.sync_block.__init__(self,
            name="ble_redis_source",
            in_sig=None,
            out_sig=None)
        self.subprefix = f"__keyspace@0__"

        self.db = redis.Redis(host="127.0.0.1", port=6379, db=0)
        if self.db.config_get("notify-keyspace-events") != "KEA":
            self.db.config_set("notify-keyspace-events", "KEA")

        self.message_port_register_out(pmt.string_to_symbol("zigbee"))
        self.message_port_register_out(pmt.string_to_symbol("wifi"))
        self.message_port_register_out(pmt.string_to_symbol("ble"))

        self.WIFI_KEY = f"{self.subprefix}:Trans:wifi"
        self.ZIGBEE_KEY = f"{self.subprefix}:Trans:zigbee"
        self.BLE_KEY = f"{self.subprefix}:Trans:ble"

        self.thread = threading.Thread(target=self.run)

    def event_handler(self, msg):
        try:
            key = msg["channel"].decode("utf-8")
            if key in [self.WIFI_KEY, self.ZIGBEE_KEY, self.BLE_KEY]:
                split_key = key.split(":")
                db_key = ":".join([i for i in split_key[1:]])
                msg_ptcl = split_key[2].lower()
                if db_key:
                    msg = self.db.get(db_key).decode("utf-8")
                    self.message_port_pub(pmt.string_to_symbol(msg_ptcl), pmt.intern(msg))
        except Exception as exp:
            e_type, e_obj, e_tb = sys.exc_info()
            print(f"db_key = {db_key}")
            print(f"[Redis Source] Exception: {exp}. At line {e_tb.tb_lineno}")
            return
        pass

    def run(self):
        self.pubsub = self.db.pubsub()
        self.pubsub.psubscribe(**{f"{self.subprefix}:Trans:wifi": self.event_handler, f"{self.subprefix}:Trans:zigbee": self.event_handler, f"{self.subprefix}:Trans:ble":self.event_handler})
        self.redis_thread = self.pubsub.run_in_thread(sleep_time=0.01)

    def start(self):
        self.thread.start()
        return True

    def stop(self):
        self.thread.join()
        if self.redis_thread:
            self.redis_thread.stop()
        return True

    def work(self, input_items, output_items):
        return False

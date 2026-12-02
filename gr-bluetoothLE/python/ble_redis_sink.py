#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2026 gr-bluetoothLE author.
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

import redis
import pmt
import json
import time
import sys
import socket
import numpy
from gnuradio import gr

class ble_redis_sink(gr.sync_block):
    """
    docstring for block ble_redis_sink
    """
    def __init__(self):
        gr.sync_block.__init__(self,
            name="ble_redis_sink",
            in_sig=None,
            out_sig=None)
        
        self.redis_db = redis.Redis(host='localhost', port=6379, db=0)
        self.pipeline = self.redis_db.pipeline()

        self.message_port_register_in(pmt.string_to_symbol("pdu"))
        self.set_msg_handler(pmt.string_to_symbol("pdu"), self.parse_pdu_into_db)

    def parse_pdu_into_db(self, pdu):
        print(f"pdu: {pdu}")
        try:
            if pmt.is_pair(pdu):
                msg = pmt.cdr(pdu)
                pmt_vector = pmt.to_python(msg)
            else:
                msg = pmt.symbol_to_string(pdu)

            # print(f"[B Sink] msg: {msg}, {type(msg)}")
            cur_time = time.time()
            msg_int = int("0X"+msg, 16)
            # print(f"msg: {msg_int}, time: {cur_time}")

            # Transfer the received packet to the gateway node
            # This will trigger the GatewayNode.rf_upon_rx() function
            print(f"db.set {msg}")
            self.redis_db.set("Trans:RX:ble", msg)

            # rx_d_id = self.checking_timing()
            # if rx_d_id is not None:
            #     print("Report someone success reply")

            """
            if pmt.is_u8vector(msg):
                vector = pmt.u8vector_elements(msg)
                payload = "".join([chr(r) for r in vector[13:len(vector)-2]])
                print(f"[B Sink] payload: {payload}")
                self.pipeline.set(self.key, payload)

            self.pipeline.execute()
            self.pipeline.reset()
            """
        except Exception as exp:
            e_type, e_obj, e_tb = sys.exc_info()
            print(f"[BLE Sink] {exp}. At line {e_tb.tb_lineno}")
            return
        pass

    def work(self, input_items, output_items):
        return False

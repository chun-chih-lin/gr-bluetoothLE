#!/usr/bin/env python
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
"""
ble_addr_filter: lets a gateway keep only the packets addressed to it.

Put it between BLE Burst RX "out" and the Redis queue sink:
    ble_burst_rx --out--> ble_addr_filter --mine---> ble_redis_queue_sink
                                          --others-> (optional: overheard packets)

Reads dst from the PDU payload hex at byte offset dst_offset, length dst_len
(defaults match ble_rf_sig_gen_addr: [src 1B][dst 1B][data]).

mode:
    "all"        pass everything to "mine" (old behaviour)
    "mine"       only dst == my_addr
    "mine_bcast" dst == my_addr or dst == broadcast (ff..ff)   [default]
Packets that are not passed to "mine" go to "others" (they are still useful:
overheard RSSI/link info for the association learner).

my_addr: hex string, e.g. "01". If empty, it is read from Redis key
redis_addr_key (default "SELF:ID", which GatewayNode sets from Gateway_info.json)
and refreshed every refresh_s seconds. my_addr and mode are settable at runtime
(GRC callbacks set_my_addr / set_mode), or by writing Redis key
mode_key (default "BLE:FILTER:MODE").
"""
import time
import pmt
from gnuradio import gr

MODES = ("all", "mine", "mine_bcast")


class ble_addr_filter(gr.basic_block):
    def __init__(self, my_addr="", mode="mine_bcast", dst_offset=1, dst_len=1,
                 redis_addr_key="SELF:ID", mode_key="BLE:FILTER:MODE", refresh_s=2.0,
                 redis_host="localhost", redis_port=6379):
        gr.basic_block.__init__(self, name="ble_addr_filter", in_sig=None, out_sig=None)
        self.dst_offset, self.dst_len = int(dst_offset), int(dst_len)
        self.bcast = "ff" * self.dst_len
        self.redis_addr_key, self.mode_key, self.refresh_s = redis_addr_key, mode_key, float(refresh_s)
        self._r = None
        if redis_addr_key or mode_key:
            try:
                import redis
                self._r = redis.Redis(host=redis_host, port=redis_port, db=0, decode_responses=True)
            except Exception as e:
                print(f"[BLE Addr Filter] Redis not available ({e}); using parameters only")
        self._fixed_addr = bool(my_addr)
        self.my_addr = self._norm(my_addr) if my_addr else None
        self.set_mode(mode)
        self._next_refresh = 0.0
        self.n_mine = self.n_others = 0
        self.message_port_register_in(pmt.intern("in"))
        self.message_port_register_out(pmt.intern("mine"))
        self.message_port_register_out(pmt.intern("others"))
        self.set_msg_handler(pmt.intern("in"), self.handle)

    def _norm(self, v):
        v = str(v).lower().replace("0x", "")
        return format(int(v, 16), f"0{2 * self.dst_len}x")[-2 * self.dst_len:]

    # ---- runtime control
    def set_my_addr(self, v):
        self._fixed_addr = bool(v)
        self.my_addr = self._norm(v) if v else None

    def set_mode(self, m):
        m = str(m).strip().lower()
        if m not in MODES:
            print(f"[BLE Addr Filter] unknown mode {m!r}, keeping {getattr(self, 'mode', 'mine_bcast')}")
            return
        self.mode = m

    def _refresh_from_redis(self):
        now = time.time()
        if self._r is None or now < self._next_refresh:
            return
        self._next_refresh = now + self.refresh_s
        try:
            if not self._fixed_addr and self.redis_addr_key:
                v = self._r.get(self.redis_addr_key)
                if v is not None:
                    # SELF:ID is a gateway number (e.g. "0", "1"): use it as the address value
                    self.my_addr = format(int(v), f"0{2 * self.dst_len}x")
            if self.mode_key:
                m = self._r.get(self.mode_key)
                if m:
                    self.set_mode(m)
        except Exception as e:
            print(f"[BLE Addr Filter] Redis read failed: {e}")
            self._next_refresh = now + 10 * self.refresh_s

    # ---- message path
    def handle(self, msg):
        self._refresh_from_redis()
        pdu = pmt.symbol_to_string(msg) if pmt.is_symbol(msg) else str(pmt.to_python(msg))
        # burst_rx/packet_sink print the payload with format(int,'x'), which drops a
        # leading zero nibble; pad back to whole bytes
        if len(pdu) % 2:
            pdu = "0" + pdu
        a = 2 * self.dst_offset
        dst = pdu[a:a + 2 * self.dst_len]
        print(f"{dst = }, {self.my_addr = }")
        if self.mode == "all":
            ok = True
        elif self.my_addr is None:
            ok = False                     # don't know who I am yet
        elif self.mode == "mine":
            ok = dst == self.my_addr
        else:
            ok = dst == self.my_addr or dst == self.bcast

        if ok:
            self.n_mine += 1
            self.message_port_pub(pmt.intern("mine"), pmt.intern(pdu))
        else:
            self.n_others += 1
            self.message_port_pub(pmt.intern("others"), pmt.intern(pdu))

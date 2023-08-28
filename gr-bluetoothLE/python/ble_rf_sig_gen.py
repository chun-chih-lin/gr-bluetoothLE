#!/usr/bin/env python
# -*- coding: utf-8 -*-
#
# Copyright 2023 gr-bluetoothLE author.
#
# This is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3, or (at your option)
# any later version.
#
# This software is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this software; see the file COPYING.  If not, write to
# the Free Software Foundation, Inc., 51 Franklin Street,
# Boston, MA 02110-1301, USA.
#


import numpy
import pmt
import json
from gnuradio import gr

class ble_rf_sig_gen(gr.basic_block):
    def __init__(self):
        gr.basic_block.__init__(self,
            name="ble_rf_sig_gen",
            in_sig=None,
            out_sig=None)

        self.message_port_register_in(pmt.string_to_symbol("pdu in"))
        self.set_msg_handler(pmt.string_to_symbol("pdu in"), self.pdu_in)
        self.message_port_register_out(pmt.string_to_symbol("tx out"))

    def pdu_in(self, pdu):
        print(f"pdu_in pdu: {pdu}, {type(pdu)}")
        if pmt.is_pair(pdu):
            msdu = pmt.to_python(pmt.car(pdu))
        elif pmt.is_symbol(pdu):
            msdu = pmt.symbol_to_string(pdu)
        else:
            return

        print(f"msdu = {msdu}")

    def forecast(self, noutput_items, ninput_items_required):
        #setup size of input_items[i] for work call
        for i in range(len(ninput_items_required)):
            ninput_items_required[i] = noutput_items

    def general_work(self, input_items, output_items):
        return False

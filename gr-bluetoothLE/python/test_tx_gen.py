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
from gnuradio import gr

import pmt
textboxValue = ""

class test_tx_gen(gr.sync_block):
    """
    docstring for block test_tx_gen
    """
    def __init__(self):
        gr.sync_block.__init__(self,
            name="test_tx_gen",
            in_sig=None,
            out_sig=[numpy.complex64])

        self.message_port_register_in(pmt.intern('msg in'))
        self.set_msg_handler(pmt.intern('msg in'), self.handle_msg)

    def handle_msg(self, msg):
        global textboxValue
        textboxValue = pmt.symbol_to_string(msg)


    def work(self, input_items, output_items):
        global textboxValue
        _len = len(textboxValue)
        out = output_items[0]
        if (_len > 0):
            print(f"Something is input: {textboxValue}")
            print(f"First 10 ele: {out[0:10]}")
            for x in range(_len):
                out[x] = x+1j*x
                print(f"{x}: {out[x]}")
            textboxValue = ""
            return len(output_items[0])
        else:
            return len(output_items[0])



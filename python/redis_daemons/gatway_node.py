# import numpy as np
# import time
# import random
# import string
# import sys, os
import redis as redis
import json
import socket

from RedisObject import RedisObject
from UDPObject import UDPObject

class GatewayNode(RedisObject, UDPObject):
    """docstring for GatewayNode"""
    def __init__(self, subprefix, agentkey):
        RedisObject.__init__(self, "GatewayNode", subprefix, agentkey)
        UDPObject.__init__(self)
        print(self.db.keys('*'))
        self.start_udp_server()
        self.central_ip_address = "130.127.199.221"

    def event_handler(self, msg):
        key = msg["channel"].decode("utf-8")
        split_key = key.split(":")
        db_key = ":".join([i for i in split_key[1:]])
        msg_ptcl = split_key[2].lower()
        if db_key:
            msg = self.db.get(db_key).decode("utf-8")
            print(f"{msg = }")

            # TODO: after receiving enough data, send the report to central node
            self.send_udp_to(f"Some observed state: {msg}", tgt_ip=self.central_ip_address)

    def start_udp_server(self):
        while True:
            data, addr = self.udp_sock.recvfrom(1024)
            trimed_data = data.decode().strip()
            
            if trimed_data.upper() == "QUIT":
                print("Get QUIT signal.")
                print("Stopping redis service.")
                self.thread.stop()
                print("Stopping udp service.")
                return
            else:
                print(f"Received message: {trimed_data}. From {addr}")
                self.parse_joint_actions(trimed_data)
        pass

    # =====================================================
    # parsing joint action from the Central Node
    def parse_joint_actions(self, joint_a):
        print(f"{joint_a = }")
        pass
        
def main():
    print('Running Action Agent...')
    GatewayNode("GATEWAY:ACTION:*", "GATEWAY:ACTION")
    pass

if __name__ == '__main__':
    main()
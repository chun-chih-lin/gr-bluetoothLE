import numpy as np
import redis as redis
import time
import json
import random
import string
import sys, os
import socket
import threading
import traceback

from RedisObject import RedisObject
from UDPObject import UDPObject

EPOCH = 10

class CentralNodeAgent(RedisObject, UDPObject):
    """
        The Central Node listens to UDP msg on port 52002
        The Central Node sends UDP msg on port 52001
        The Central Node communicates Redis-db on port 6379

        To terminate Redis in agent: set CENTRAL:ACTION quit
        To terminate the entire agent: 
            nc -u {ip_address}  52002
            quit
    """
    def __init__(self, subprefix, agentkey):
        RedisObject.__init__(self, "CentralNodeAgent", subprefix, agentkey)
        UDPObject.__init__(self)
        self.init_for_gateway()
        self.init_event_obj()

    def init_for_gateway(self):
        self.gateway_info = self.get_config("Gateway_info.json")
        self.gw_ip = []
        for gw in self.gateway_info["Gateways"]:
            self.gw_ip.append(gw["Ipaddress"])
        print(f"{self.gw_ip = }")
        self.reset_gw_observe()
        pass

    def event_handler(self, msg):
        print("New event_handler")

    def start_udp_server(self):
        self.udp_is_up = 1
        while True:
            try:
                data, addr = self.udp_sock.recvfrom(1024)
                trimed_data = data.decode().strip()
                
                if trimed_data.upper() == "QUIT":
                    print("Get QUIT signal.")
                    print("Stopping redis service.")
                    self.udp_is_up = 0
                    self.event_obj.set()
                    self.thread.stop()
                    print("Stopping udp service.")
                    return
                else:
                    print(f"Received message: {trimed_data}. From {addr}")
                    incoming_addr = addr[0]
                    print(incoming_addr)
                    gw_id = self.gw_ip.index(incoming_addr)
                    self.send_udp_to("This is an ACK", tgt_ip=incoming_addr)

                    if self.gw_observe[gw_id] == 0:
                        # This is the first time the node gets something from the gateway
                        # Process the incoming information, and set the observe list to 1
                        self.gw_observe[gw_id] = 1                    
                        # TODO: Should parse the message and determine the next action.
                        
                    if all(self.gw_observe):
                        # Received information all gateways, proceed to the next epoch.
                        self.event_obj.set()
                    else:
                        print("Waiting for the remaining gateway.")
            except Exception as exp:
                print(f'[Action] Exception occurs: {exp}')

    def init_event_obj(self):
        # The event obj determine whether the training process should go to the next iteration or not
        print("Initializing event object...")
        self.event_obj = threading.Event()
        self.udp_thread = threading.Thread(target=self.start_udp_server)
        self.udp_thread.start()

    def reset_gw_observe(self):
        self.gw_observe = [0 for i in self.gw_ip]
    # ========================================================================
    # Getter
    def get_config(self, filename):
        with open(filename, 'rb') as file:
            return json.load(file)
        
def main():
    try:
        print('Running CentralNodeAgent Agent...')
        central_node = CentralNodeAgent("CENTRAL:ACTION:*", "CENTRAL:ACTION")

        for epoch in range(EPOCH):
            print(f"Epoch #{epoch}-------------------------")
            central_node.reset_gw_observe()

            if central_node.udp_is_up:
                # Only wait if udp is up
                # ---------------------------------------------------------
                # wait for enought information and then do the learning.
                central_node.event_obj.clear()
                central_node.event_obj.wait()
                print("Get the signal. Process to the next epoch.")
            else:
                print("UDP is terminated. Abort.")
                exit()
    except Exception as exp:
        traceback.print_exc()
        exit()
    pass

if __name__ == '__main__':
    main()
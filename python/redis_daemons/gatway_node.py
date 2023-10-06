import numpy as np
import redis as redis
import time
import json
import random
import string
import sys, os
import socket

from RedisObject import RedisObject

class GatewayNode(RedisObject):
    """docstring for GatewayNode"""
    def __init__(self, arg):
        super(GatewayNode, self).__init__("GatewayNode", subprefix, agentkey)
        print(self.db.keys('*'))

    def event_handler(self, msg):
        print("New event_handler")
        
def main():
    print('Running Action Agent...')
    CentralNodeAgent("GATEWAY:ACTION:*", "GATEWAY:ACTION")
    pass

if __name__ == '__main__':
    main()
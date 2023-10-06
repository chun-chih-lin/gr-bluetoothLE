import numpy as np
import redis as redis
import time
import json
import random
import string
import sys, os
import socket

from RedisObject import RedisObject

class CentralNodeAgent(RedisObject):
    """docstring for CentralNodeAgent"""
    def __init__(self, subprefix, agentkey):
        super(CentralNodeAgent, self).__init__("CentralNodeAgent", subprefix, agentkey)
        print(self.db.keys('*'))
        
    def event_handler(self, msg):
        print("New event_handler")

def main():
    print('Running Action Agent...')
    CentralNodeAgent("CENTRAL:ACTION:*", "CENTRAL:ACTION")
    pass

if __name__ == '__main__':
    main()
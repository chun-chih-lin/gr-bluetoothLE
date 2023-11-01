import socket
import threading

class UDPObject(object):
    """docstring for UDPObject"""
    def __init__(self):
        super(UDPObject, self).__init__()
        self.name = "UDP Service"
        
        # Setup UDP Service
        self.udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.get_ip_addr()
        self.UDP_TX_PORT = 52001
        self.UDP_RX_PORT = 52002
        self.udp_sock.bind((self.UDP_IP, self.UDP_RX_PORT))

    def start_udp_server(self):
        while True:
            data, addr = self.udp_sock.recvfrom(1024)
            trimed_data = data.decode().strip()
            
            if trimed_data.upper() == "QUIT":
                print("Get QUIT signal.")
                print("Stopping udp service.")
                return
            else:
                print(f"Received message: \n\t{trimed_data}\nFrom {addr}")

    def get_ip_addr(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        self.UDP_IP = sock.getsockname()[0]
        print(f"My UDP IP is {self.UDP_IP}")
        sock.close()

    # =========================================================
    # UDP Actions
    # Send UDP message
    def send_udp_to(self, msg, tgt_ip, tgt_port=52002):
        self.udp_sock.sendto(msg.encode(), (f"{tgt_ip}", tgt_port))
        pass

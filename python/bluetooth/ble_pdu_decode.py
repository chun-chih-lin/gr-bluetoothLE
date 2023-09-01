import numpy as np
import scipy
import scipy.io as io
from scipy import special
from scipy import signal
import os.path
import matplotlib.pyplot as plt

from os import system as os_system

r = os_system('cls')
if r != 0:
	os_system('clear')

# ==========================================================
def hex_to_bits(hex_str, bit_len=4):
	return format(int(hex_str, 16), 'b').zfill(bit_len)

def crc24(data):
	poly = 16778843
	poly_init = 0x555555
	data_int = int(data, 2)
	ori_data_len = len(data)
	crc_len = 24
	# print(f"poly     : {format(poly, f'0{crc_len}b')}")
	# print(f"poly init:  {format(poly_init, f'0{crc_len}b')}")
	# print(f"data:    :  {format(data_int, f'0{ori_data_len}b')}")

	plot_idx = [1, 3, 4, 6, 9, 10]
	
	crc = poly_init

	for i in range(ori_data_len-1, 0-1, -1):
		cur_bit = data_int >> i & 1
		msb = crc >> (crc_len - 1)
		xor_ret = cur_bit^msb
		crc = crc << 1 | xor_ret
		if xor_ret & 0x1:
			for idx in plot_idx:
				crc ^= 1 << idx
		crc = crc & 0xFFFFFF
	# print(f"CRC: {format(ret, f'0{crc_len}b')}")
	crc_append = data_int << 24 | crc
	return crc_append, crc

# ==========================================================
def get_preamble():
	return [0, 1, 0, 1, 0, 1, 0, 1]

def get_access_address():
	return [0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 1, 1, 0, 0, 0, 1]
	# return [1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 1, 1, 0, 1, 1, 1, 0, 1, 0, 0, 0, 1, 1, 1, 0]

def generate_phy_frame(preamble_bits, access_addr_bits, pdu_bits):
	return preamble_bits + access_addr_bits + pdu_bits

def bit_to_array(bit_data, ary_len):
	return [1 if bit_data>>(i-1)&0x1 == 1 else 0 for i in range(ary_len, 0, -1)]

# ==========================================================

def generate_payload(adv_address, message_bytes):
	def adv_address_to_bits(hex_str):
		output_bits = ""
		for hex_seg in hex_str:
			bit_seg = format(int(hex_seg, 16), 'b').zfill(4)
			output_bits = output_bits + bit_seg
		return output_bits[::-1]

	def pdu_data_to_bits(hex_str):
		output_bits = ""
		for i in range(int(len(hex_str)/2)):
			hex_odd = hex_str[2*i]
			hex_even = hex_str[2*i+1]
			combine = hex_to_bits(hex_odd) + hex_to_bits(hex_even)
			output_bits = f"{output_bits}{combine[::-1]}"
		return output_bits

	adv_address_bits = adv_address_to_bits(adv_address)
	message_bytes_bits = pdu_data_to_bits(message_bytes)

	payload_bits = f"{adv_address_bits}{message_bytes_bits}"
	payload_len = int(len(payload_bits)/8)
	return payload_bits, payload_len

def generate_header(payload_len):
	tx_address, rx_address, pduTypeCode = generate_header_fields()
	rfu = '0'
	channel_selection = '0'
	pdu_length = bin(payload_len).replace("0b", "").zfill(8)
	return f"{pduTypeCode}{rfu}{channel_selection}{tx_address}{rx_address}{pdu_length[::-1]}"

def generate_header_fields():
	tx_address = '1'
	rx_address = '0'
	pduTypeCode = '0000'
	return tx_address, rx_address, pduTypeCode

# ==========================================================
def bits_ary_to_dec(bits):
	o = 0
	for b in range(len(bits)-1, -1, -1):
		o = o + bits[b]*pow(2, b)
	return o

def get_pdu_length(bits):
	pduTypeCode = bits[0:4]
	rfu = bits[4]
	channel_selection = bits[5]
	tx_address = bits[6]
	rx_address = bits[7]
	pdu_length = bits[8:]

	return bits_ary_to_dec(pdu_length)

def bit2hex(bits):
	bits = bits[::-1]
	bit_1 = ''.join(map(str, bits[0:4]))
	bit_2 = ''.join(map(str, bits[4:8]))

	hex_1 = format(int(bit_1, 2), 'x')
	hex_2 = format(int(bit_2, 2), 'x')
	return hex_1 + hex_2

def pdu_to_hex(bits):
	_len = len(bits)
	msg_str = ""
	adv_addr = ""
	for k in range(5, -1, -1):
		byte = bits[8*k:8*(k+1)]
		adv_addr = adv_addr + bit2hex(byte)

	for k in range(6, int(_len/8)):
		byte = bits[8*k:8*(k+1)]
		msg_str = msg_str + bit2hex(byte)
	return adv_addr, msg_str

# ==========================================================
def decode_mac(phy_bits):
	frame_start_idx = None
	acc_address_idx = None
	header_idx = None
	for k, v in enumerate(phy_bits):
		if k+8 >= len(phy_bits):
			return False
		elif np.array_equal(phy_bits[k:k+8], get_preamble()):
			frame_start_idx = k
			acc_address_idx = frame_start_idx + 8
			header_idx = acc_address_idx + 32
			msg_start_idx = header_idx + 16
			break
	if frame_start_idx is None:
		return False

	acc_address = phy_bits[acc_address_idx:acc_address_idx+32]
	pdu_length = get_pdu_length(phy_bits[header_idx:header_idx+16])
	ttl_pdu = phy_bits[msg_start_idx:msg_start_idx+pdu_length*8]
	adv_addr, msg_str = pdu_to_hex(ttl_pdu)

# ==========================================================

def main():
	adv_address = '1234567890AB'			#12
	message_bytes = '0123456789ABCDEF'		#16
	# message_bytes = '5513e6c5f16a54dc'		#16

	payload_bits, payload_len = generate_payload(adv_address, message_bytes)
	header = generate_header(payload_len)
	ttl_pdu = f"{header}{payload_bits}"
	ttl_pdu_bytes = list(int(ttl_pdu, 2).to_bytes(len(ttl_pdu) // 8, 'big'))
	ttl_pdu_crc, crc = crc24(ttl_pdu)
	ttl_pdu_crc_ary = bit_to_array(ttl_pdu_crc, len(ttl_pdu)+24)

	phy_bits = generate_phy_frame(get_preamble(), get_access_address(), ttl_pdu_crc_ary)

	decode_mac(phy_bits)

	pass

if __name__ == '__main__':
	main()
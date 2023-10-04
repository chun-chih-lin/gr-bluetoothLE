import numpy as np
import scipy
import scipy.io as io
from scipy import special
# from scipy import signal
import os.path
import matplotlib.pyplot as plt

from os import system as os_system
import time

r = os_system('cls')
if r != 0:
	os_system('clear')


def reverse_bits_seq(dec_v, n_bits):
	ret = 0
	for i in range(n_bits):
		ret <<= 1
		ret |= dec_v & 1
		dec_v >>= 1
	return ret

def adv_address_to_bits_ary(hex_str):
	output_bits = ""
	for hex_seg in hex_str:
		output_bits = output_bits + format(int(hex_seg, 16), 'b').zfill(4)
	return output_bits[::-1]

def adv_address_to_bits_bit(hex_str):
	output_dec = 0
	hex_bits = 4
	for i, hex_seg in enumerate(hex_str[::-1]):
		hex_to_dec = int(hex_seg, 16)
		# output_dec <<= hex_bits
		# output_dec |= hex_to_dec

		output_dec <<= 1
		output_dec |= hex_to_dec & 1

		output_dec <<= 1
		hex_to_dec >>= 1
		output_dec |= hex_to_dec & 1

		output_dec <<= 1
		hex_to_dec >>= 1
		output_dec |= hex_to_dec & 1

		output_dec <<= 1
		hex_to_dec >>= 1
		output_dec |= hex_to_dec & 1
	return output_dec

def hex_to_bits(hex_str, bit_len=4):
	return format(int(hex_str, 16), 'b').zfill(bit_len)

def pdu_data_to_bits(hex_str):
	output_bits = ""
	for i in range(int(len(hex_str)/2)):
		hex_odd = hex_str[2*i]
		hex_even = hex_str[2*i+1]
		combine = hex_to_bits(hex_odd) + hex_to_bits(hex_even)
		output_bits = f"{output_bits}{combine[::-1]}"
	return output_bits

def pdu_data_to_bits_2(hex_str):
	output_bits = ""
	for i in range(int(len(hex_str)/2)):
		hex_odd = hex_str[2*i]
		hex_even = hex_str[2*i+1]
		combine = format(int(hex_odd, 16), 'b').zfill(4) + format(int(hex_even, 16), 'b').zfill(4)
		output_bits = f"{output_bits}{combine[::-1]}"
	return output_bits

def pdu_data_to_bits_3(hex_str):
	output_bits = ""
	for i in range(int(len(hex_str)/2)):
		combine = format(int(hex_str[2*i], 16), 'b').zfill(4) + format(int(hex_str[2*i+1], 16), 'b').zfill(4)
		output_bits = f"{output_bits}{combine[::-1]}"
	return output_bits

def main():
	adv_address = '1234567890AB'			#12

	t_time = 10000

	type_1_start = round(time.time()*1000)
	for i in range(t_time):
		ret_1 = pdu_data_to_bits(adv_address)
	type_1_end = round(time.time()*1000)

	type_2_start = round(time.time()*1000)
	for i in range(t_time):
		ret_2 = pdu_data_to_bits_2(adv_address)
	type_2_end = round(time.time()*1000)

	type_3_start = round(time.time()*1000)
	for i in range(t_time):
		ret_3 = pdu_data_to_bits_3(adv_address)
	type_3_end = round(time.time()*1000)

	print(type_1_end-type_1_start)
	print(type_2_end-type_2_start)
	print(type_3_end-type_3_start)
	print(ret_1)
	print(ret_2)
	print(ret_3)

	pass

if __name__ == '__main__':
	main()
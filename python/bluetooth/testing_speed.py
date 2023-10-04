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

def main():
	adv_address = '1234567890AB'			#12

	t_time = 1000

	type_1_start = round(time.time()*1000)
	for i in range(t_time):
		ret_1 = adv_address_to_bits_ary(adv_address)
	type_1_end = round(time.time()*1000)

	type_2_start = round(time.time()*1000)
	for i in range(t_time):
		ret_2 = adv_address_to_bits_bit(adv_address)
	type_2_end = round(time.time()*1000)

	print(type_1_end-type_1_start)
	print(type_2_end-type_2_start)
	print(ret_1)
	print(format(ret_2, 'b').zfill(48))

	pass

if __name__ == '__main__':
	main()
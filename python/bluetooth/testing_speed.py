import numpy as np
import math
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

def get_gaussian_filter(bandwidthBitPeriodProduct=0.5, samplePerSymbol=8):
	time_stamp = np.arange(-1, 1+1/samplePerSymbol, 1/samplePerSymbol)
	alpha = 2*np.pi*bandwidthBitPeriodProduct/np.sqrt(np.log(2))
	gauss_filter = np.array([qfunc(alpha*(2*t - bandwidthBitPeriodProduct)) - qfunc(alpha*(2*t + bandwidthBitPeriodProduct)) for t in time_stamp])
	K = np.pi/2/np.sum(gauss_filter)/(2*bandwidthBitPeriodProduct)
	return gauss_filter*K

def upsample_bits(bits, upsample_v=16):
	upsampled_bits = np.zeros((bits.shape[0]*upsample_v, ))
	for i, v in enumerate(bits):
		upsampled_bits[i*upsample_v] = v
	return upsampled_bits

def qfunc(x):
    return 0.5-0.5*math.erf(x/np.sqrt(2))

def bit_to_array(bit_data, ary_len):
	return [1 if bit_data>>(i-1)&0x1 == 1 else 0 for i in range(ary_len, 0, -1)]

def bit_to_nrz(bits):
	return np.array([1 if b > 0 else -1 for b in bits])

def GMSK_Mod(bitArray, gauss_filter, sps=8, modIndex=17, pulseLen=1):
	# gauss_filter = get_gaussian_filter(bandwidthBitPeriodProduct=0.5, samplePerSymbol=8)
	nrz_bits = bit_to_nrz(bitArray)

	odd_bits = upsample_bits(nrz_bits[0::2], upsample_v=sps*2)
	even_bits = upsample_bits(nrz_bits[1::2], upsample_v=sps*2)

	g_filter_odd = np.concatenate((np.convolve(gauss_filter, odd_bits), np.zeros((sps, ))))
	g_filter_even = np.concatenate((np.zeros((sps, )), np.convolve(gauss_filter, even_bits)))

	b_t = g_filter_odd + g_filter_even
	c_t = np.array([np.sum(b_t[i:]) for i, v in enumerate(b_t)])

	return [np.cos(theta)-1j*np.sin(theta) for theta in c_t]

def main():
	adv_address = '1234567890AB'			#12

	t_time = 100
	pdu_bits = pdu_data_to_bits(adv_address)
	print(f"{pdu_bits = }, {len(pdu_bits) = }")
	phy_bits = bit_to_array(int(pdu_bits), len(pdu_bits))

	G_FILTER = get_gaussian_filter()

	type_1_start = round(time.time()*1000)
	for i in range(t_time):
		ret_1 = GMSK_Mod(phy_bits, G_FILTER)
	type_1_end = round(time.time()*1000)

	# type_2_start = round(time.time()*1000)
	# for i in range(t_time):
	# 	ret_2 = pdu_data_to_bits_2(adv_address)
	# type_2_end = round(time.time()*1000)

	# type_3_start = round(time.time()*1000)
	# for i in range(t_time):
	# 	ret_3 = pdu_data_to_bits_3(adv_address)
	# type_3_end = round(time.time()*1000)

	print(type_1_end-type_1_start)
	# print(type_2_end-type_2_start)
	# print(type_3_end-type_3_start)
	# print(ret_1)
	# print(ret_2)
	# print(ret_3)

	pass

if __name__ == '__main__':
	main()
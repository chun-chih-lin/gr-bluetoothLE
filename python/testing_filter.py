import numpy as np
from scipy import special
from scipy import signal
# import scipy.signal
import matplotlib.pyplot as plt

import time

from os import system as os_system
r = os_system('cls')
if r != 0:
	os_system('clear')

# -----------------------------------
def get_preamble():
	return [0, 1, 0, 1, 0, 1, 0, 1]

def get_access_address():
	return [0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 1, 1, 0, 0, 0, 1]

def get_temp_pdu():
	return [1, 0, 0, 1, 1, 0, 1, 0, 0, 1, 0, 0, 0, 1, 1, 0, 0, 1, 1, 0, 1, 1, 1, 1, 0, 0, 1, 1, 1, 0, 1, 1, 
			0, 0, 1, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 1, 0, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 
			1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 1, 1, 1, 0, 0, 1, 
			1, 1, 0, 0, 0, 1, 0, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 1, 1, 1, 0, 0, 
			1, 0, 1, 0, 0, 1, 1, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 1, 1]

def get_gaussian_filter(bandwidthBitPeriodProduct=0.5, samplePerSymbol=8):
	time_stamp = np.arange(-1, 1+1/samplePerSymbol, 1/samplePerSymbol)
	alpha = 2*np.pi*bandwidthBitPeriodProduct/np.sqrt(np.log(2))
	gauss_filter = np.array([qfunc(alpha*(2*t - bandwidthBitPeriodProduct)) - qfunc(alpha*(2*t + bandwidthBitPeriodProduct)) for t in time_stamp])
	K = np.pi/2/np.sum(gauss_filter)/(2*bandwidthBitPeriodProduct)
	return gauss_filter*K

def bit_to_nrz(bits):
	return np.array([1 if b > 0 else -1 for b in bits])

def upsample_bits(bits, upsample_v=16):
	upsampled_bits = np.zeros((bits.shape[0]*upsample_v, ))
	for i, v in enumerate(bits):
		upsampled_bits[i*upsample_v] = v
	return upsampled_bits

# -----------------------------------
# Modulation
def GMSK_Mod(bitArray, sps=8, modIndex=17, pulseLen=1):
	gauss_filter = get_gaussian_filter(bandwidthBitPeriodProduct=0.5, samplePerSymbol=8)
	nrz_bits = bit_to_nrz(bitArray)

	odd_bits = upsample_bits(nrz_bits[0::2], upsample_v=sps*2)
	even_bits = upsample_bits(nrz_bits[1::2], upsample_v=sps*2)

	g_filter_odd = np.concatenate((signal.convolve(gauss_filter, odd_bits), np.zeros((sps, ))))
	g_filter_even = np.concatenate((np.zeros((sps, )), signal.convolve(gauss_filter, even_bits)))

	b_t = g_filter_odd + g_filter_even
	c_t = np.array([np.sum(b_t[i:]) for i, v in enumerate(b_t)])

	i_sig = [np.cos(s) for s in c_t]
	q_sig = [-np.sin(s) for s in c_t]

	return np.array([x+1j*y for x, y in zip(i_sig, q_sig)]), i_sig, q_sig
	
def qfunc(x):
	return 0.5-0.5*special.erf(x/np.sqrt(2))

# -----------------------------------
def remove_dc(x):
	return x - (np.mean(x.real) + 1j*np.mean(x.imag))

def my_lfilter(b_ary, x_ary):
	ret = np.zeros((len(b_ary), ), dtype=complex)
	for k, _ in enumerate(ret):
		ret[k] = np.sum([b_ary[m]*x_ary[k-m] for m in range(k+1)])
	return ret
# -----------------------------------

def main():
	# preamble_bits = get_preamble()
	# access_addr_bits = get_access_address()
	# preamble_wave, i_v, q_v = GMSK_Mod(preamble_bits + access_addr_bits)

	# ref_preamble_wave = np.conjugate(preamble_wave[::-1])
	# preamble_wave = remove_dc(preamble_wave)
	# y_lfilter = signal.lfilter(ref_preamble_wave, 1, preamble_wave)
	# y_lfilter_abs = np.abs(y_lfilter)

	# threshold = 500

	# timeoffsets = np.argwhere(y_lfilter_abs > threshold)
	# # print(f"{len(timeoffsets)}")

	# complex_ary = np.array([1+1j, 2+3j])
	# complex_ary_mean = np.mean(complex_ary)
	# # print(f"{complex_ary = }, {complex_ary_mean = }")

	
	# # preamble_wave = [1+1j, 2+3j, 1-1j, -5-2j, -1+2j]
	# # preamble_wave = np.array([1+1j, 2+3j, 2+1j])
	# # ref_preamble_wave = np.conjugate(preamble_wave[::-1])
	# # print(f"    {preamble_wave = }")
	# # print(f"{ref_preamble_wave = }")
	# y_lfilter = signal.lfilter(ref_preamble_wave, 1, preamble_wave)
	# my_lfilter_ret = my_lfilter(ref_preamble_wave, preamble_wave)

	# # plt.plot(y_lfilter_abs, 'k')
	# # plt.plot(y_lfilter.real, 'b-')
	# # plt.plot(y_lfilter.imag, 'r-')

	# # plt.plot(my_lfilter_ret.real, 'b-.', marker='*')
	# # plt.plot(my_lfilter_ret.imag, 'r-.', marker='*')
	# # plt.show()

	front_rand_ary = np.random.randint(2, size = 20)
	back_rand_ary = np.random.randint(2, size = 10)
	np_preamble = np.array(get_preamble())
	np_access_address = np.array(get_access_address())
	temp_pdu = np.array(get_temp_pdu())
	print(f"{np_preamble.shape = }")
	print(f"{np_access_address.shape = }")
	np_pkt_start = np.concatenate((np_preamble, np_access_address))
	rand_ary_w_preamble = np.concatenate((np.concatenate((np.concatenate((front_rand_ary, np_pkt_start)), temp_pdu)), back_rand_ary))

	convolve_ret = np.convolve(rand_ary_w_preamble, np_pkt_start[::-1])
	find_ret = np.argwhere(convolve_ret == 22)
	print(f"{find_ret = }")

	i = 0
	search = 0
	detect_win = 0

	length_info = 0
	d_length = 0

	copied_pdu_len = 0
	copied_pdu = 0

	# ori = 280740831472383
	bits = [1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 1, 0, 1, 0, 1, 0, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1]
	ori = sum([v*pow(2, k) for k, v in enumerate(bits[::-1])])
	tmp = int('{:08b}'.format(ori)[::-1], 2)
	print(f"{ori = }, {format(ori, 'x')}")
	print(f"{tmp = }, {format(tmp, 'x')}")

	byte_bit_cnt = 0
	tmp_byte = 0
	ttl_byte = 0
	while i < len(bits):
		byte_bit_cnt += 1
		tmp_byte = tmp_byte << 1
		# if bits[i] == 1:
		tmp_byte |= bits[i]
		if byte_bit_cnt % 16 == 0:
			print(f"----\nBefore: {format(ttl_byte, 'x')}")
			ttl_byte = ttl_byte << 16
			print(f"{format(tmp_byte, 'x')}, {tmp_byte}, {format(tmp_byte, '016b')}")
			tmp = int('{:016b}'.format(tmp_byte)[::-1], 2)
			print(f"{format(tmp, 'x')}, {tmp}, {format(tmp, '016b')}")
			ttl_byte |= int('{:016b}'.format(tmp_byte)[::-1], 2)
			print(f"After: {format(ttl_byte, 'x')}")
			tmp_byte = 0
		i += 1
	pdu_str = format(ttl_byte, 'x')
	print(f"ttl_byte: {format(ttl_byte, 'x')}")
	print(f"{pdu_str = }, {type(pdu_str) = }")


	if True:
		return

	preamble_byte = 0x556B7D9171
	i = 0
	while i < len(rand_ary_w_preamble):
		if search == 0:
			print(f"---\nSearching... {i = }")
			while i < len(rand_ary_w_preamble):
				detect_win = detect_win << 1
				if rand_ary_w_preamble[i]:
					detect_win |= 1
				detect_win &= 0xffffffffff
				
				if preamble_byte == detect_win:
					print(f"Found the start of the frame! {i = }")
					print(f"Detected: {format(detect_win, 'x')}")
					search = 1
					print("To Header Info")
					i += 1
					break
				i += 1
			print(f"Searched. {i = }")
		elif search == 1:
			print(f"---\nHeader getting... {i = }")
			while i < len(rand_ary_w_preamble):
				length_info = length_info << 1
				if rand_ary_w_preamble[i]:
					length_info |= 1
				length_info &= 0xFFFF
				d_length += 1
				if d_length == 16:
					print(f"Header: {format(length_info, 'x')}")
					length_info &= 0xFF
					print(f"{length_info = }, {format(length_info, 'x')}")
					search = 2
					print("To PDU Extraction")
					i += 1
					break

				i += 1
			print(f"Got header. {i = }")
		else:
			print(f"---\nCopying PDU...")
			while i < len(rand_ary_w_preamble):
				copied_pdu = copied_pdu << 1
				if rand_ary_w_preamble[i]:
					copied_pdu |= 1
				copied_pdu_len += 1

				if copied_pdu_len >= length_info:
					print(f"Got all the PDU")
					search = 0
					print(f"To Search")
					print(f"Copied PDU: {format(copied_pdu, 'x')}, {i = }")
					i += 1
					break
				i += 1
	print(f"consume(0, {i}), {len(rand_ary_w_preamble) = }")
	temp = 0
	temp_pdu_int = sum([int(v)*pow(2, k) for k, v in enumerate(temp_pdu)])
	print(f"temp_pdu: {format(temp_pdu_int, 'x')}, {len(temp_pdu) = }")


	# np_convole_time_start = round(time.time()*1000)
	# for i in range(1000):
	# 	convolve_ret = np.convolve(rand_ary_w_preamble, np_pkt_start[::-1])
	# 	find_ret = np.argwhere(convolve_ret == 22)
	# np_convole_time_end = round(time.time()*1000)
	# print(f"np_convole_time: {np_convole_time_end-np_convole_time_start}, {find_ret = }")


	# np_mask = np.ones((np_pkt_start.shape))
	# print(f"{rand_ary_w_preamble.shape = }, {np_mask.shape = }")
	# mask_convolve = np.convolve(rand_ary_w_preamble, np_mask)
	# mask_ret = np.argwhere(mask_convolve == 22)

	# print(f"{find_ret = }")
	# print(f"{mask_ret = }")
	# ret = np.intersect1d(find_ret, mask_ret)
	# print(f"{ret = }")

if __name__ == '__main__':
	main()
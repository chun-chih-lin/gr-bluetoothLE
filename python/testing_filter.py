import numpy as np
from scipy import special
from scipy import signal
# import scipy.signal
import matplotlib.pyplot as plt

# -----------------------------------
def get_preamble():
	return [0, 1, 0, 1, 0, 1, 0, 1]

def get_access_address():
	return [0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 1, 1, 0, 0, 0, 1]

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
	preamble_bits = get_preamble()
	access_addr_bits = get_access_address()
	preamble_wave, i_v, q_v = GMSK_Mod(preamble_bits + access_addr_bits)
	print(f"{preamble_wave.shape}")

	ref_preamble_wave = np.conjugate(preamble_wave[::-1])
	# print(f"{preamble_wave.shape = }")
	# print(f"{ref_preamble_wave.shape = }")
	preamble_wave = remove_dc(preamble_wave)
	y_lfilter = signal.lfilter(ref_preamble_wave, 1, preamble_wave)
	# print(f"{y_lfilter.shape = }")
	y_lfilter_abs = np.abs(y_lfilter)

	threshold = 500

	timeoffsets = np.argwhere(y_lfilter_abs > threshold)
	print(f"{len(timeoffsets)}")



	
	complex_ary = np.array([1+1j, 2+3j])
	complex_ary_mean = np.mean(complex_ary)
	# print(f"{complex_ary = }, {complex_ary_mean = }")

	
	# preamble_wave = [1+1j, 2+3j, 1-1j, -5-2j, -1+2j]
	# preamble_wave = np.array([1+1j, 2+3j, 2+1j])
	# ref_preamble_wave = np.conjugate(preamble_wave[::-1])
	# print(f"    {preamble_wave = }")
	# print(f"{ref_preamble_wave = }")
	y_lfilter = signal.lfilter(ref_preamble_wave, 1, preamble_wave)
	my_lfilter_ret = my_lfilter(ref_preamble_wave, preamble_wave)

	# plt.plot(y_lfilter_abs, 'k')
	plt.plot(y_lfilter.real, 'b-')
	plt.plot(y_lfilter.imag, 'r-')

	plt.plot(my_lfilter_ret.real, 'b-.', marker='*')
	plt.plot(my_lfilter_ret.imag, 'r-.', marker='*')
	plt.show()

	# searching_flag = 1
	# while True:
	# 	if searching_flag:
	# 		print("Searching")
	# 		for k in range(50):
	# 			if k > 10:
	# 				searching_flag = 0
	# 				print(f"{k}, end of searching.")
	# 				break
	# 		if searching_flag:
	# 			print("Shoudn't be here")
	# 	else:
	# 		searching_flag = 1
	# 		print("Searched")
	# 		return
	# 	pass
	# pass

if __name__ == '__main__':
	main()
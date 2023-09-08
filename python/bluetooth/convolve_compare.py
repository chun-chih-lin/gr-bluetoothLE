import numpy as np
import scipy
import scipy.io as io
from scipy import special
from scipy import signal
import os.path
import matplotlib.pyplot as plt
import math

from os import system as os_system
import time

r = os_system('cls')
if r != 0:
	os_system('clear')

def get_gaussian_filter(bandwidthBitPeriodProduct=0.5, samplePerSymbol=8):
	time_stamp = np.arange(-1, 1+1/samplePerSymbol, 1/samplePerSymbol)
	alpha = 2*np.pi*bandwidthBitPeriodProduct/np.sqrt(np.log(2))
	gauss_filter = np.array([qfunc(alpha*(2*t - bandwidthBitPeriodProduct)) - qfunc(alpha*(2*t + bandwidthBitPeriodProduct)) for t in time_stamp])
	K = np.pi/2/np.sum(gauss_filter)/(2*bandwidthBitPeriodProduct)
	return gauss_filter*K

def qfunc(x):
	return 0.5-0.5*special.erf(x/np.sqrt(2))

def bit_to_nrz(bits):
	return np.array([1 if b > 0 else -1 for b in bits])

def main():
	bitArray = [0, 1, 0, 1, 0, 1, 0, 1]
	nrz_bits = bit_to_nrz(bitArray)
	sps = 8
	gauss_filter = get_gaussian_filter(bandwidthBitPeriodProduct=0.5, samplePerSymbol=8)

	scipy_convolve_time_start = round(time.time()*1000)
	for i in range(10000):
		scipy_convolve = signal.convolve(gauss_filter, nrz_bits)
	scipy_convolve_time_end = round(time.time()*1000)

	np_convolve_time_start = round(time.time()*1000)
	for i in range(10000):
		numpy_convolve = np.convolve(gauss_filter, nrz_bits)
	np_convolve_time_end = round(time.time()*1000)

	print(f"{scipy_convolve = }, {scipy_convolve.shape = }")
	print(f"{numpy_convolve = }, {numpy_convolve.shape = }")
	print(f"{scipy_convolve_time_end-scipy_convolve_time_start}, {np_convolve_time_end-np_convolve_time_start}")

	x = 1.28
	special_erf_time_start = round(time.time()*1000)
	for i in range(10000):
		special_erf = special.erf(x/np.sqrt(2))
	special_erf_time_end = round(time.time()*1000)

	math_erf_time_start = round(time.time()*1000)
	for i in range(10000):
		math_erf = math.erf(x/np.sqrt(2))
	math_erf_time_end = round(time.time()*1000)
	print(f"{special_erf = }, {math_erf = }")
	print(f"{special_erf_time_end-special_erf_time_start}, {math_erf_time_end-math_erf_time_start}")



	pass

if __name__ == '__main__':
	main()
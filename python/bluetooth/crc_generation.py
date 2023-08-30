import numpy as np
import os.path
from os import system as os_system

r = os_system('cls')
if r != 0:
	os_system('clear')

def crc24(data):
	data_int = int(data, 2)
	ori_data_len = len(data)
	print(f"{bin(data_int)}")

	poly = 16778843
	poly_init = 0x555555

	crc_len = 24
	numerator = data_int << crc_len
	numerator_len = ori_data_len + crc_len

	print("--")

	sub_bit_ary = None
	print(f"{numerator_len = }")
	for bit_i in range(numerator_len, 0, -1):
		
		next_bit = numerator >> bit_i - 1 & 1
		print(f"=== {bit_i = }, Next bit: {next_bit}")
		# print(next_bit, end='')
		# continue
		if bit_i == numerator_len:
			print(f"poly init: {format(poly_init << 1, f'0{crc_len}b')}")
			sub_bit_ary = poly_init << 1 | next_bit
			print(f"num: {format(sub_bit_ary, f'0{crc_len+1}b')}")
			print(f"pol: {format(poly, f'0{crc_len+1}b')}")
			sub_bit_ary = sub_bit_ary ^ poly
			print(f"ret:  {format(sub_bit_ary, f'0{crc_len}b')}")
		else:
			first_bit = sub_bit_ary >> (crc_len-1)
			# print(f"{format(sub_bit_ary, f'0{25}b')}, {bin(first_bit) = }, {sub_bit_ary.bit_length() = }")
			sub_bit_ary = sub_bit_ary << 1 | next_bit
			if first_bit & 0x1:
				print(f"First bit is 1")
				print(f"num: {format(sub_bit_ary, f'0{crc_len+1}b')}")
				print(f"pol: {format(poly, f'0{crc_len+1}b')}")
				sub_bit_ary = sub_bit_ary ^ poly
			else:
				print(f"First bit is 0")
			sub_bit_ary = sub_bit_ary & 0xFFFFFF
			print(f"ret:  {format(sub_bit_ary, f'0{crc_len}b')}")
	print(f"{bin(sub_bit_ary & 0xFFFFFF) = }")

def crc24_2(data):
	data_int = int(data, 2)
	ori_data_len = len(data)
	print(f"{bin(data_int)}")

	poly = 28606465
	# poly = 16778843
	# poly_init = 0xaaaaaa
	poly_init = 0x555555
	
	crc_len = 24

	numerator = data_int << crc_len
	numerator_len = ori_data_len + crc_len

	print("--")

	sub_bit_ary = None
	print(f"{numerator_len = }")
	for bit_i in range(numerator_len, 0, -1):
		
		next_bit = numerator >> bit_i - 1 & 1
		print(f"=== {bit_i = }, Next bit: {next_bit}")
		# print(next_bit, end='')
		# continue
		if bit_i == numerator_len:
			print(f"poly init: {format(poly_init << 1, f'0{crc_len}b')}")
			sub_bit_ary = poly_init << 1 | next_bit
			print(f"num: {format(sub_bit_ary, f'0{crc_len+1}b')}")
			print(f"pol: {format(poly, f'0{crc_len+1}b')}")
			sub_bit_ary = sub_bit_ary ^ poly
			print(f"ret:  {format(sub_bit_ary, f'0{crc_len}b')}")
		else:
			first_bit = sub_bit_ary >> (crc_len-1)
			# print(f"{format(sub_bit_ary, f'0{25}b')}, {bin(first_bit) = }, {sub_bit_ary.bit_length() = }")
			sub_bit_ary = sub_bit_ary << 1 | next_bit
			if first_bit & 0x1:
				print(f"First bit is 1")
				print(f"num: {format(sub_bit_ary, f'0{crc_len+1}b')}")
				print(f"pol: {format(poly, f'0{crc_len+1}b')}")
				sub_bit_ary = sub_bit_ary ^ poly
			else:
				print(f"First bit is 0")
			sub_bit_ary = sub_bit_ary & 0xFFFFFF
			print(f"ret:  {format(sub_bit_ary, f'0{crc_len}b')}")
	print(f"{bin(sub_bit_ary & 0xFFFFFF) = }")

def crc24_bitwise(data):
	poly = 16778843
	poly_init = 0x555555
	data_int = int(data, 2)
	ori_data_len = len(data)
	crc_len = 24
	# print(f"poly     : {format(poly, f'0{crc_len}b')}")
	# print(f"poly init:  {format(poly_init, f'0{crc_len}b')}")
	# print(f"data:    :  {format(data_int, f'0{ori_data_len}b')}")

	plot_idx = [1, 3, 4, 6, 9, 10]
	
	ret = poly_init

	for i in range(ori_data_len-1, 0-1, -1):
		cur_bit = data_int >> i & 1
		msb = ret >> (crc_len - 1)
		xor_ret = cur_bit^msb
		ret = ret << 1 | xor_ret
		if xor_ret & 0x1:
			for idx in plot_idx:
				ret ^= 1 << idx
		ret = ret & 0xFFFFFF
	# print(f"CRC: {format(ret, f'0{crc_len}b')}")
	return ret

def main():
	bit_str = '00000010011100001101010100001001000111100110101000101100010010001000000011000100101000101110011010010001110101011011001111110111'
	# bit_str = '0110'
	bit_str_int = int(bit_str, 2)
	print(f"{type(bit_str_int)}, {bit_str_int = }")
	# crc24(bit_str)
	crc24_bitwise(bit_str)

	# crc16('01000001')
	pass


if __name__ == '__main__':
	main()
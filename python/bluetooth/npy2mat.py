from scipy.io import savemat
import numpy as np

tx_wave = np.load("numpy_gen_tx.npy")
savemat("numpy_gen_tx.mat", {'tx_wave': tx_wave})
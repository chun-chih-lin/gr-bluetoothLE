clc
clear
close all
%%
addpath('../../Matlab/Functions')

python_gen = load('numpy_gen_tx.mat').tx_wave;

complexSaveToFile("./", "python_gen_09_07", python_gen)
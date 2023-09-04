clc
clear
close all
%%
addpath('./Functions')

% 37 ff ad 89 71 b0 ba 3a 10 fb a0 74 e2 48 b7 7b 28 a0 6e 53 
rf_source = readComplexFromFile('./', 'rf_source');
ble_waveform = rf_source(9.06e5:9.1e5-1);

sps = 8;
accessAddress = [0 1 1 0 1 0 1 1 0 1 1 1 1 1 0 1 1 0 0 ...
                1 0 0 0 1 0 1 1 1 0 0 0 1]';
phyMode = 'LE1M';
channelIndex = 17;

rxCfg = struct(Mode=phyMode,SamplesPerSymbol=sps,ChannelIndex=channelIndex,...
    DFPacketType='Disabled',AccessAddress=accessAddress);
rxCfg.CoarseFreqCompensator = comm.CoarseFrequencyCompensator(Modulation="OQPSK",...
                                         SampleRate=sps*(1+strcmp(phyMode,'LE1M'))*1e6,...
                                         SamplesPerSymbol=2*sps,...
                                         FrequencyResolution=30)
disp("setting preamble detector")
rxCfg.PreambleDetector = comm.PreambleDetector(Detections="First");


rxDCFree = ble_waveform - mean(ble_waveform);
rxFreqComp = rxCfg.CoarseFreqCompensator(rxDCFree);


[rxBits, recAccessAddress, dtMt, prbIdx] = helperBLEPracticalReceiver(ble_waveform, rxCfg);
rxBits'
complexSaveToFile("./", "trimed_ble_waveform", ble_waveform)
fig = figure();
subplot(2, 1, 1)
plot(real(ble_waveform))
hold on
plot(imag(ble_waveform))
hold on
xline(prbIdx)
grid on
ylim([-1.1, 1.1])
title("raw waveform")

subplot(2, 1, 2)
plot(real(rxFreqComp))
hold on
plot(imag(rxFreqComp))
hold on
xline(prbIdx)
grid on
title("freq compensated waveform")
fig.Position = [100, 500, 1600, 400];


rf_source = readComplexFromFile("./", "ble_1_record_30bytes_no_whiten_fffe_10M_samp");
rf_source = rf_source(1e4:3e4);
sps = 10;
rxCfg = struct(Mode=phyMode,SamplesPerSymbol=sps,ChannelIndex=channelIndex,...
    DFPacketType='Disabled',AccessAddress=accessAddress);
rxCfg.CoarseFreqCompensator = comm.CoarseFrequencyCompensator(Modulation="OQPSK",...
                                         SampleRate=sps*(1+strcmp(phyMode,'LE1M'))*1e6,...
                                         SamplesPerSymbol=2*sps,...
                                         FrequencyResolution=30)
disp("setting preamble detector")
rxCfg.PreambleDetector = comm.PreambleDetector(Detections="First");
[rxBits,recAccessAddress, dtMt, prbIdx] = helperBLEPracticalReceiver(rf_source, rxCfg);

figure();
yyaxis left
plot(real(rf_source), 'b-')
hold on
plot(imag(rf_source), 'r-')
yyaxis right
plot(real(dtMt), 'k')
hold on
xline(prbIdx, 'g')
grid on





























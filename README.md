# gr-bluetoothLE

# How to connect to USRP B210
1. find the udev rule under folder:  
```console
cd ./gnuradio38/src/uhd/host/utils/
```

2. copy the rule to specific destination  
```console
cp ./uhd-usrp.rules /etc/udev/rules.d/
```

3. activate rule  
```console
sudo udevadm control --reload-rules
udevadm trigger
```

4. probe the device
```console
uhd_usrp_probe
```
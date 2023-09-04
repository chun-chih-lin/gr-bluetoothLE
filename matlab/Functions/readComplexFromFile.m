function complexWaveform = readComplexFromFile(file_folder, load_file_name)
    f = fopen(strcat(file_folder, load_file_name), 'rb');
    values = fread(f, Inf, 'float');
    fclose(f);
    complexWaveform = values(1:2:length(values)) + 1i*values(2:2:length(values));
end
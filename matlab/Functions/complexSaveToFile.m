function complexSaveToFile(file_folder, save_file_name, complex_array)
%     if size(complex_array, 2) > size(complex_array, 1)
%         complex_array = complex_array.';
%     end
    data_to_file = assemble_complex_from_re_im(real(complex_array), imag(complex_array));

    file = fopen(strcat(file_folder, save_file_name), 'w');
    fwrite(file, data_to_file, 'float');
    fclose(file);
end

function complex_arry_to_save = assemble_complex_from_re_im(real_part, imag_part)
    len_real = length(real_part);
    complex_arry_to_save = zeros(1, len_real);
    
    for i = 1:len_real
        complex_arry_to_save(i*2-1) = real_part(i);
        complex_arry_to_save(i*2) = imag_part(i);
    end
end
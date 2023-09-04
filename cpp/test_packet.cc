// C Program to demonstrate use of bitwise operators
#include <stdio.h>
int main()
{
    // a = 5(00000101), b = 9(00001001)
    unsigned char a = 5, b = 9;

 
    // The result is 00000001
    printf("a = %d, b = %d\n", a, b);
    printf("a&b = %d\n", a & b);
 
    // The result is 00001101
    printf("a|b = %d\n", a | b);
 
    // The result is 00001100
    printf("a^b = %d\n", a ^ b);
 
    // The result is 11111010
    printf("~a = %d\n", a = ~a);
 
    // The result is 00010010
    printf("b<<1 = %d\n", b << 1);
 
    // The result is 00000100
    printf("b>>1 = %d\n", b >> 1);

    // c = 0101 1010
    unsigned char c = 0x5a;

    // The result is 0000 0101 1010
    printf("c = %d\n", c);

    // The result is 0001 0110 1000
    printf("c << 2 = %d\n", c << 2);
    c |= c << 2;
    // The result is 0000 0111 1010
    printf("c |= c << 2 = %d\n", c);
 
    return 0;
   
}
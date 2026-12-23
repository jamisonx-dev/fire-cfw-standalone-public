/* Runs pages through the firmware's own checker. Build beside fw/fireseq: gcc -I<fireseq> check_uni.c <fireseq>/uni.c
   stdin: one page a line, "<sum> <len> <byte> <byte> ..." */
#include <stdio.h>
#include "uni.h"
int main(void)
{
    unsigned sum, len, n = 0, bad = 0;
    static uint8_t b[2048];
    while (scanf("%u %u", &sum, &len) == 2) {
        for (unsigned i = 0; i < len; i++) { unsigned x; if (scanf("%u", &x) != 1) return 2; b[i] = (uint8_t)x; }
        n++;
        if (uni_check(b, len) != UR_OK || uni_sum(b, len) != sum) bad++;
    }
    printf("%u pages, %u refused\n", n, bad);
    return bad || !n;
}

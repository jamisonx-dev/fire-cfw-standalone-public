/* tinymem.c against the host's C library: every length 0-70, every alignment, overlaps both ways, guard bytes around. */
#include <stdio.h>
#include <string.h>
#define TINYMEM_TEST
#include "tinymem.c"
static uint8_t a[256], b[256];
static void fill(void) { for (int i = 0; i < 256; i++) a[i] = b[i] = (uint8_t)(i * 37 + 11); }
static int sgn(int v) { return (v > 0) - (v < 0); }
int main(void)
{
    int bad[6] = {0};
    for (int n = 0; n <= 70; n++) for (int d = 0; d < 80; d++) for (int s = 0; s < 80; s++) {
        fill(); if (tiny_memmove(a + 8 + d, a + 8 + s, n) != a + 8 + d) bad[0]++;
        memmove(b + 8 + d, b + 8 + s, n); if (memcmp(a, b, 256)) bad[0]++;
        if (d < 8 && s < 8) {
            fill(); if (tiny_memcpy(a + 8 + d, a + 140 + s, n) != a + 8 + d) bad[1]++;
            memcpy(b + 8 + d, b + 140 + s, n); if (memcmp(a, b, 256)) bad[1]++;
            fill(); if (tiny_memset(a + 8 + d, s * 71 - 9, n) != a + 8 + d) bad[2]++;
            memset(b + 8 + d, s * 71 - 9, n); if (memcmp(a, b, 256)) bad[2]++;
            memset(a, 5, 256); memset(b, 5, 256); a[8 + d + s] = 250; a[8 + d + n] ^= 128;
            if (sgn(tiny_memcmp(a + 8 + d, b + 8 + d, n)) != sgn(memcmp(a + 8 + d, b + 8 + d, n))) bad[3]++;
            if (sgn(tiny_memcmp(b + 8 + d, a + 8 + d, n)) != sgn(memcmp(b + 8 + d, a + 8 + d, n))) bad[3]++;
            memset(a, 200, 256); a[8 + d + n] = 0; if (tiny_strlen((char *)a + 8 + d) != (size_t)n) bad[4]++;
            memset(b, 7, 256); if (tiny_strcpy((char *)b + 90 + s, (char *)a + 8 + d) != (char *)b + 90 + s) bad[5]++;
            if (memcmp(b + 90 + s, a + 8 + d, n + 1) || b[90 + s + n + 1] != 7 || b[89 + s] != 7) bad[5]++;
        }
    }
    static const char *const NM[6] = {"memmove", "memcpy", "memset", "memcmp", "strlen", "strcpy"};
    int fails = 0;
    for (int i = 0; i < 6; i++) if (bad[i]) { printf("FAIL %s (%d)\n", NM[i], bad[i]); fails++; }
    if (fails) { printf("tinymem_test: %d FAILED\n", fails); return 1; }
    printf("tinymem_test: all passed (6 checks)\n");
    return 0;
}

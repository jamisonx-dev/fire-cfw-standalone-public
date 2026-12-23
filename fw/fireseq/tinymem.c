/* Small memcpy / memmove / memset / memcmp / strlen / strcpy, used instead of the C library's.
   Debian's newlib links its fast versions even with nano.specs: 1224 bytes for these six (measured 2026-12-22), and the
   app area is full. These copy a word at a time when both sides line up (the big copies: screen, step pool), else bytes.
   used: LTO must keep them, the compiler adds calls to them by itself. no-tree-loop-distribute-patterns: otherwise the
   compiler turns each loop back into a call to the very function it is in. Tested by tinymem_test.c. */
#include <stddef.h>
#include <stdint.h>
#ifdef TINYMEM_TEST
#define FN(n) tiny_##n
#else
#define FN(n) n
#endif
#define KEEP __attribute__((used, noinline, optimize("no-tree-loop-distribute-patterns")))
typedef uint32_t __attribute__((may_alias)) word_t;

/* memcpy and memmove both call this. Never let one call the other by name: GCC turns a memmove of restrict pointers into
   memcpy, so memcpy became a jump to itself and the first v0.50 image hung at power-on (2026-12-22). tinymem_check.sh,
   run by every build, refuses an image where one of these reaches itself or a sister. */
KEEP static void *move(void *d, const void *s, size_t n)
{
    uint8_t *a = d;
    const uint8_t *b = s;
    if ((uintptr_t)a - (uintptr_t)b >= n) {             /* forwards is safe (also when d is below s) */
        if (!(((uintptr_t)a | (uintptr_t)b) & 3))
            for (; n >= 4; n -= 4, a += 4, b += 4) *(word_t *)a = *(const word_t *)b;
        while (n--) *a++ = *b++;
    } else {
        a += n; b += n;
        if (!(((uintptr_t)a | (uintptr_t)b) & 3))
            for (; n >= 4; n -= 4) { a -= 4; b -= 4; *(word_t *)a = *(const word_t *)b; }
        while (n--) *--a = *--b;
    }
    return d;
}

KEEP void *FN(memmove)(void *d, const void *s, size_t n) { return move(d, s, n); }

KEEP void *FN(memcpy)(void *restrict d, const void *restrict s, size_t n) { return move(d, s, n); }

KEEP void *FN(memset)(void *d, int c, size_t n)
{
    uint8_t *a = d;
    if (!((uintptr_t)a & 3)) {
        uint32_t w = (uint8_t)c * 0x01010101u;
        for (; n >= 4; n -= 4, a += 4) *(word_t *)a = w;
    }
    while (n--) *a++ = (uint8_t)c;
    return d;
}

KEEP int FN(memcmp)(const void *x, const void *y, size_t n)
{
    const uint8_t *a = x, *b = y;
    for (; n--; a++, b++) if (*a != *b) return *a - *b;
    return 0;
}

KEEP size_t FN(strlen)(const char *s) { const char *p = s; while (*p) p++; return (size_t)(p - s); }

KEEP char *FN(strcpy)(char *restrict d, const char *restrict s) { char *p = d; while ((*p++ = *s++)) { } return d; }

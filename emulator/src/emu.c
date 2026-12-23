/* FLAME emulator: the hardware behind the unchanged firmware. Replaces fire_hw.c, oled.c, store_hw.c, usb_descriptors.c.
   Time: every main-loop pass moves a simulated clock on by PASS_US. When it reaches the time the page asked for, the
   firmware pauses until the page asks for more, so notes leave with exact simulated times. */
#include "stm32f4xx.h"
#include "fire_hw.h"
#include "draw.h"
#include "oled.h"
#include "store.h"
#include "hostm.h"
#include <emscripten.h>
#define PASS_US 250u

emu_rcc_t emu_rcc; emu_pwr_t emu_pwr; emu_rtc_t emu_rtc; emu_mpu_t emu_mpu; emu_scb_t emu_scb; emu_dwt_t emu_dwt; emu_cd_t emu_cd;
emu_flash_t emu_flash; emu_gpio_t emu_gpio; emu_tim_t emu_tim2; emu_otg_t emu_otg;
static emu_iwdg_t iwdg;
uint32_t SystemCoreClock;
uint32_t _enoinit, _estack;
uint8_t usb_ident;

EM_ASYNC_JS(void, js_pause, (void), { await Module.emuPause(); });
EM_JS(void, js_midi, (double us, int cable, const uint8_t *p, int n), { Module.emuMidi(us, cable, HEAPU8.slice(p, p + n)); });
EM_JS(void, js_reset, (int dfu), { Module.emuReset(!!dfu); throw new Error("EMU_RESET"); });
_Noreturn void NVIC_SystemReset(void) { js_reset((int)emu_rtc.BKP0R); __builtin_trap(); }

/* ---- time ---- */
void SysTick_Handler(void);
static uint64_t t_us, t_ms_at = 1000, t_stop;
emu_iwdg_t * __attribute__((noinline)) emu_pass(void)
{
    t_us += PASS_US;
    emu_tim2.CNT = (uint32_t)t_us;
    while (t_us >= t_ms_at) { t_ms_at += 1000; SysTick_Handler(); }
    while (t_us >= t_stop) js_pause();
    return &iwdg;
}
EMSCRIPTEN_KEEPALIVE void emu_until(double us) { t_stop = (uint64_t)us; }
EMSCRIPTEN_KEEPALIVE double emu_now(void) { return (double)t_us; }

/* ---- pads, buttons, knobs, lights ---- */
volatile uint8_t led_level[LED_COUNT], led_fine[LED_COUNT], led_dual, led_pad_lock, t4_gap_us, t4_len_us, tim4_bench;
volatile vdd_stat_t vdd_stat;
t4_note_t t4_note;
rin_t rin;
static uint8_t evq[64], evq_w, evq_r, in_stable[29];
static int turn[5];                                 /* knobs 1-4, SELECT */
EMSCRIPTEN_KEEPALIVE void emu_key(int idx, int down)
{
    if (idx < 0 || idx >= IN_COUNT || (in_stable[idx >> 3] >> (idx & 7) & 1) == !!down) return;
    in_stable[idx >> 3] ^= (uint8_t)(1u << (idx & 7));
    uint8_t n = (uint8_t)((evq_w + 1) & 63);
    if (n != evq_r) { evq[evq_w] = (uint8_t)(idx | (down ? 0x80 : 0)); evq_w = n; }
}
EMSCRIPTEN_KEEPALIVE void emu_turn(int k, int d) { if (k >= 0 && k < 5) turn[k] += d; }
int fire_event(void)
{
    if (evq_r == evq_w) return rin_event(&rin);
    int e = evq[evq_r];
    evq_r = (uint8_t)((evq_r + 1) & 63);
    return e;
}
bool fire_held(int i) { return (in_stable[i >> 3] >> (i & 7) & 1) || rin_held(&rin, i); }
int fire_encoder_take(void) { int v = turn[4]; turn[4] = 0; return v + rin_turn_take(&rin, RIN_SELECT); }
int fire_encoder_pending(void) { return turn[4] + rin_turn_pending(&rin, RIN_SELECT); }
int fire_knob_take(int k) { int v = turn[k]; turn[k] = 0; return v + rin_turn_take(&rin, k); }
int fire_knob_pending(int k) { return turn[k] + rin_turn_pending(&rin, k); }
void fire_knobs_poll(void) {}
void fire_vdd_reset(void) {}
void fire_hw_init(void) {}
void leds_clear(void) { memset((void *)led_level, 0, sizeof led_level); memset((void *)led_fine, 0, sizeof led_fine); }
static uint8_t led_out[LED_COUNT];                  /* 0-255 on-time, both slots together */
EMSCRIPTEN_KEEPALIVE const uint8_t *emu_leds(void)
{
    int w = led_dual ? hm_weight() : 0;
    for (int i = 0; i < LED_COUNT; i++) {
        int m = led_level[i] > LED_FRAMES ? LED_FRAMES : led_level[i], f = led_fine[i] > LED_FRAMES ? LED_FRAMES : led_fine[i];
        led_out[i] = (uint8_t)((m * (256 - w) + f * w) * 255 / (256 * LED_FRAMES));
    }
    return led_out;
}

/* ---- screen ---- */
static uint8_t shown[FB_W * FB_H / 8];
void oled_init(void) {}
bool oled_busy(void) { return false; }
bool oled_flush(void) { memcpy(shown, fb, sizeof shown); return true; }
EMSCRIPTEN_KEEPALIVE const uint8_t *emu_screen(void) { return shown; }

/* ---- the save area: like real flash, writing only clears bits ---- */
static uint32_t area[STORE_AREA_SIZE / 4];
const uint8_t *store_area = (const uint8_t *)area;
static int saves;
bool store_hw_erase(void) { memset(area, 0xFF, sizeof area); saves++; return true; }
bool store_hw_program(uint32_t off, const uint32_t *w, uint32_t n)
{
    bool ok = true;
    for (uint32_t i = 0; i < n; i++) { area[off / 4 + i] &= w[i]; ok &= area[off / 4 + i] == w[i]; }
    saves++;
    return ok;
}
EMSCRIPTEN_KEEPALIVE uint8_t *emu_flash_area(void) { return (uint8_t *)area; }
EMSCRIPTEN_KEEPALIVE int emu_saves(void) { return saves; }

/* ---- USB MIDI ---- */
static uint8_t inq[1024][4]; static unsigned inq_w, inq_r;
bool tud_midi_mounted(void) { return true; }
EMSCRIPTEN_KEEPALIVE void emu_midi_in(int a, int b, int c, int d)
{
    if (inq_w - inq_r >= 1024) return;
    uint8_t *p = inq[inq_w++ & 1023];
    p[0] = (uint8_t)a; p[1] = (uint8_t)b; p[2] = (uint8_t)c; p[3] = (uint8_t)d;
}
bool tud_midi_packet_read(uint8_t p[4])
{
    if (inq_r == inq_w) return false;
    memcpy(p, inq[inq_r++ & 1023], 4);
    return true;
}
bool tud_midi_packet_write(const uint8_t p[4])
{
    static const uint8_t len[16] = {0, 0, 2, 3, 3, 1, 2, 3, 3, 3, 3, 3, 2, 2, 3, 1};
    js_midi((double)t_us, p[0] >> 4, p + 1, len[p[0] & 15]);
    return true;
}
uint32_t tud_midi_stream_write(uint8_t cable, const uint8_t *b, uint32_t n) { js_midi((double)t_us, cable, b, (int)n); return n; }

int fw_main(void);
EMSCRIPTEN_KEEPALIVE void emu_boot(void) { fw_main(); }
EMSCRIPTEN_KEEPALIVE void emu_blank(void) { memset(area, 0xFF, sizeof area); }

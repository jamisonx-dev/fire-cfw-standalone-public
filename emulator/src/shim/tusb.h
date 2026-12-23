/* Emulator stand-in for TinyUSB: MIDI goes to / comes from the web page (emu.c). */
#ifndef EMU_TUSB_H
#define EMU_TUSB_H
#include <stdint.h>
#include <stdbool.h>
typedef struct { int role, speed; } tusb_rhport_init_t;
enum { TUSB_ROLE_DEVICE = 1, TUSB_SPEED_AUTO = 0 };
bool tud_midi_mounted(void);
bool tud_midi_packet_read(uint8_t pkt[4]);
bool tud_midi_packet_write(const uint8_t pkt[4]);
uint32_t tud_midi_stream_write(uint8_t cable, const uint8_t *b, uint32_t n);
static inline void tud_task(void) {}
static inline bool tusb_init(int port, const tusb_rhport_init_t *i) { (void)port; (void)i; return true; }
static inline void tusb_int_handler(int port, bool in_isr) { (void)port; (void)in_isr; }
#endif

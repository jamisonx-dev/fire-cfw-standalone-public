/* Emulator stand-in for the STM32 chip header. The registers are plain memory; the constants main.c uses are generated
   by build.py (regs_gen.h). Two of them do something: IWDG (the watchdog main.c feeds once per main-loop pass) moves the
   clock on and lets the browser breathe, and TIM2->CNT is that clock in microseconds. */
#ifndef EMU_STM32_H
#define EMU_STM32_H
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <math.h>
#include "tusb.h"
#include "regs_gen.h"
typedef volatile uint32_t R;
typedef struct { R CR, CFGR, PLLCFGR, CSR, AHB1ENR, AHB2ENR, APB1ENR, APB2ENR; } emu_rcc_t;
typedef struct { R CR; } emu_pwr_t;
typedef struct { R BKP0R, BKP1R, BKP2R, BKP3R, BKP4R, BKP5R, BKP6R, BKP7R, BKP8R, BKP9R, BKP10R, BKP11R, BKP12R, BKP13R,
                 BKP14R, BKP15R, BKP16R, BKP17R, BKP18R, BKP19R; } emu_rtc_t;
typedef struct { R CTRL, RNR, RBAR, RASR; } emu_mpu_t;
typedef struct { R VTOR, SHCSR, CFSR, HFSR, BFAR, MMFAR; } emu_scb_t;
typedef struct { R CTRL, COMP0, MASK0, FUNCTION0; } emu_dwt_t;
typedef struct { R DEMCR; } emu_cd_t;
typedef struct { R ACR; } emu_flash_t;
typedef struct { R MODER, OSPEEDR, AFR[2], BSRR, IDR, ODR; } emu_gpio_t;
typedef struct { R PSC, ARR, EGR, CR1, CNT, DIER; } emu_tim_t;
typedef struct { R KR, PR, RLR, SR; } emu_iwdg_t;
typedef struct { R GCCFG; } emu_otg_t;
extern emu_rcc_t emu_rcc; extern emu_pwr_t emu_pwr; extern emu_rtc_t emu_rtc; extern emu_mpu_t emu_mpu; extern emu_scb_t emu_scb;
extern emu_dwt_t emu_dwt; extern emu_cd_t emu_cd; extern emu_flash_t emu_flash; extern emu_gpio_t emu_gpio; extern emu_tim_t emu_tim2;
extern emu_otg_t emu_otg;
emu_iwdg_t *emu_pass(void);
#define RCC (&emu_rcc)
#define PWR (&emu_pwr)
#define RTC (&emu_rtc)
#define MPU (&emu_mpu)
#define SCB (&emu_scb)
#define DWT (&emu_dwt)
#define CoreDebug (&emu_cd)
#define FLASH (&emu_flash)
#define GPIOA (&emu_gpio)
#define TIM2 (&emu_tim2)
#define USB_OTG_FS (&emu_otg)
#define IWDG (emu_pass())
enum { OTG_FS_IRQn, TIM4_IRQn, DebugMonitor_IRQn };
_Noreturn void NVIC_SystemReset(void);
#define NVIC_SetPriority(i, p) ((void)0)
#define NVIC_EnableIRQ(i) ((void)0)
#define NVIC_DisableIRQ(i) ((void)0)
#define SysTick_Config(n) ((void)0)
#define __disable_irq() ((void)0)
#define __enable_irq() ((void)0)
#define __DSB() ((void)0)
#define __ISB() ((void)0)
#define __get_xPSR() 0u
extern uint32_t SystemCoreClock;
extern uint32_t _enoinit, _estack;
#define __get_MSP() ((uint32_t)&_enoinit)
/* ARM assembly (fault handlers that can never run here) disappears */
#define __asm
#define volatile(...) ((void)0)
#define naked
#endif

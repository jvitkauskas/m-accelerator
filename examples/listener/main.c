// SPDX-License-Identifier: CC0-1.0
// D0.1 passive tap. JP2 and JP3 open. No replies or writes to J12.
#include "pico/stdlib.h"
#include "hardware/pio.h"
#include "decode.h"
#include "watch.h"

#ifndef PIMORONI_PICO_PLUS2_RP2350
#error "This pin map requires the non-wireless PIM724"
#endif

enum { SCK = 1, CS = 2, MOSI = 3, PC8 = 12, TAP = 13, OWN = 14, LED = 25 };

static void output_low(unsigned pin) {
    gpio_init(pin);
    gpio_disable_pulls(pin);
    gpio_put(pin, false);
    gpio_set_input_enabled(pin, false);
    gpio_set_dir(pin, GPIO_OUT);
}

// Inspect via SWD after the 20 s capture. A long polling gap vetoes a frame.
volatile struct {
    uint32_t events[PROBE + 1], max_gap_us, last_id, last_opcode;
    bool complete;
} report;

int main(void) {
    output_low(OWN);
    output_low(TAP);
    output_low(LED);
    const unsigned inputs[] = {SCK, CS, MOSI, PC8};
    for (unsigned i = 0; i < count_of(inputs); ++i) {
        gpio_init(inputs[i]);
        gpio_disable_pulls(inputs[i]);
    }
    gpio_set_input_enabled(PC8, false);
    watch(0, SCK);
    watch(1, CS);
    gpio_put(TAP, true);
    gpio_put(LED, true);
    sleep_us(100);
    Decoder d = {.last = gpio_get(MOSI)};
    uint32_t start = time_us_32(), prev = 0;
    for (;;) {
        uint32_t t = time_us_32() - start;
        if (t >= 20000000u) break;
        unsigned pins = gpio_get_all();
        unsigned flags = pio0->irq & 3u;
        if (flags) pio0->irq = flags;
        unsigned gap = t - prev;
        prev = t;
        if (gap > report.max_gap_us) report.max_gap_us = gap;
        bool veto = gap > 10 || flags || (pins & ((1u << CS) | (1u << SCK)));
        enum event e = sample(&d, t, pins & (1u << MOSI), veto);
        if (e != NONE) ++report.events[e];
        if (e == PROBE || e == INFO) {
            report.last_id = d.bytes[6];
            report.last_opcode = d.bytes[5];
        }
    }
    gpio_put(TAP, false);
    gpio_put(LED, false);
    pio_set_sm_mask_enabled(pio0, 3, false);
    report.complete = true;
    bool match = report.events[PROBE] || report.events[INFO];
    for (;;) {
        sleep_ms(1500);
        for (unsigned n = 0; n < (match ? 2u : 1u); ++n) {
            gpio_put(LED, true);
            sleep_ms(120);
            gpio_put(LED, false);
            sleep_ms(180);
        }
    }
}

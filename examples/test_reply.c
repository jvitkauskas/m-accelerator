// SPDX-License-Identifier: CC0-1.0
// Exercise the actual turnaround loop against a simulated host.
#include <assert.h>
#include <stdio.h>
#include "decode.h"
#define REPLY_MODE 2
enum { MOSI = 0, CS = 2, SCK = 4, GPIO_IN = 0, GPIO_OUT = 1 };
static struct { unsigned irq; } pio;
#define pio0 (&pio)
static unsigned t, release_us, grant_us, drop_us, clock_us, transitions;
static bool drive;
static uint8_t frame[8];

static uint32_t time_us_32(void) {
    ++t;
    if (t == clock_us) pio.irq = 1;
    return t;
}
static bool gpio_get(unsigned pin) {
    if (pin == MOSI) return t >= grant_us && t < drop_us;
    if (pin == CS || pin == SCK) return false;
    assert(pin == 5);
    return !drive && t >= release_us;
}
static void gpio_set_dir(unsigned pin, bool output) {
    assert(pin == 5);
    if (output) assert(t >= release_us && gpio_get(MOSI) && !pio.irq);
    drive = output;
    if (transitions >= 2 && transitions < 66) {
        unsigned i = transitions-2;
        frame[i/8] = (frame[i/8] << 1) | !drive;
    }
    ++transitions;
}
#include "reply.h"

static void run(unsigned release, unsigned grant, unsigned drop, unsigned clock) {
    t = pio.irq = transitions = 0;
    queries = released = sent = aborts = bad_idle = 0;
    release_us = release;
    grant_us = grant;
    drop_us = drop;
    clock_us = clock;
    turnaround(0x5a);
    assert(!drive && queries == 1);
}
int main(void) {
    run(100, 220, 7000, 0);
    uint8_t expected[] = {'M','!',1,0x5a,1,0,1,0};
    expected[7] = crc8(expected,7);
    assert(sent == 1 && !aborts && !memcmp(frame,expected,8));
    run(0, 220, 7000, 0);
    assert(bad_idle && !transitions);
    run(8000, 220, 7000, 0);
    assert(aborts && !transitions);
    run(100, 8000, 9000, 0);
    assert(aborts && !transitions);
    run(100, 220, 7000, 175);
    assert(aborts && !transitions);
    for (unsigned i = 350; i < 6770; i += 29) {
        run(100, 220, i, 0);
        assert(aborts && !sent);
        run(100, 220, 7000, i);
        assert(aborts && !sent);
    }
    puts("PASS: reply bytes, idle, release, grant, clock veto and cancellation");
}

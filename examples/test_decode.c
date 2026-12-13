// SPDX-License-Identifier: CC0-1.0
#include "decode.h"
#include <assert.h>
#include <stdio.h>

// Inject a frame at the edges of the timing windows, including timer rollover.
// Pass a bit index to interrupt the stream with a latched CS/SCK pulse.
static enum event inject(uint8_t *frame, unsigned gap, unsigned veto) {
    Decoder d = {.edge = UINT32_MAX-1500u};
    uint32_t t = d.edge + 1100;
    assert(sample(&d, t, true, false) == NONE);
    t += 160;
    assert(sample(&d, t, false, false) == NONE);
    for (unsigned bit = 0; bit < 64; ++bit) {
        if (bit == veto) {
            assert(sample(&d, t+1, false, true) == VETO);
        }
        t += gap;
        assert(sample(&d, t, true, false) == NONE);
        t += gap + ((frame[bit/8] & (128 >> (bit%8))) ? 40 : 0);
        assert(sample(&d, t, false, false) == NONE);
    }
    assert(sample(&d, t+199, false, false) == NONE);
    enum event result = sample(&d, t+200, false, false);
    assert(sample(&d, t+201, false, false) == NONE);
    if (result == PROBE) assert(!memcmp(d.bytes, frame, 8));
    return result;
}

int main(void) {
    assert(crc8((const uint8_t *)"123456789", 9) == 0xf4);
    uint8_t frame[8] = {'M','-','A','C',1,1,0,0};
    for (unsigned id = 0; id < 256; ++id) {
        frame[6] = id;
        frame[7] = crc8(frame, 7);
        for (unsigned us = 30; us <= 50; ++us)
            assert(inject(frame, us, 64) == PROBE);
        for (unsigned i = 0; i < 64; ++i) {
            assert(inject(frame, 40, i) == NONE);
            frame[i/8] ^= 128 >> (i%8);
            assert(inject(frame, 40, 64) == BAD_CRC);
            frame[i/8] ^= 128 >> (i%8);
        }
    }
    for (unsigned i = 0; i < 6; ++i) {
        frame[i] ^= 1;
        frame[7] = crc8(frame, 7);
        assert(inject(frame, 40, 64) == UNKNOWN);
        frame[i] ^= 1;
    }
    frame[5] = 0x81;
    frame[7] = crc8(frame, 7);
    assert(inject(frame, 40, 64) == INFO);
    for (unsigned i = 0; i < 64; ++i) {
        assert(inject(frame, 40, i) == NONE);
        frame[i/8] ^= 128 >> (i%8);
        assert(inject(frame, 40, 64) == BAD_CRC);
        frame[i/8] ^= 128 >> (i%8);
    }
    Decoder d = {0};
    assert(sample(&d, 999, true, false) == NONE && d.phase == IDLE);
    assert(sample(&d, 1000, false, false) == NONE);
    assert(sample(&d, 2000, true, false) == NONE && d.phase == SYNC);
    assert(sample(&d, 2177, true, false) == TIMING);
    puts("PASS: timing windows, rollover, CRC, all IDs, single-bit flips, bus veto and unsupported requests");
}

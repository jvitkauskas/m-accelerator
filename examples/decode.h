// SPDX-License-Identifier: CC0-1.0
// Passive J12 probe, version 1. All timestamps are in microseconds.
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

enum phase { IDLE, SYNC, GAP, BIT_HIGH, TRAILER };
enum event { NONE, TIMING, VETO, BAD_CRC, UNKNOWN, INFO, PROBE };
typedef struct {
    enum phase phase;
    uint32_t edge, start;
    bool last;
    unsigned bits;
    uint8_t bytes[8];
} Decoder;

static inline uint8_t crc8(const uint8_t *p, unsigned len) {
    uint8_t crc = 0;
    for (unsigned j = 0; j < len; ++j) {
        crc ^= p[j];
        for (int i = 0; i < 8; ++i)
            crc = (crc << 1) ^ ((crc & 128) ? 7 : 0);
    }
    return crc;
}

// veto includes any captured high on CS or SCK, even between polls.
static inline enum event sample(Decoder *d, uint32_t t, bool high, bool veto) {
    uint32_t dt = t - d->edge;
    if (veto) {
        bool active = d->phase != IDLE;
        d->phase = IDLE;
        d->edge = t;
        d->last = high;
        return active ? VETO : NONE;
    }
    bool edge = high != d->last;
    d->last = high;
    if (edge) d->edge = t;
    switch (d->phase) {
    case IDLE:
        if (edge && high && dt >= 1000) {
            d->phase = SYNC;
            d->start = t;
        }
        return NONE;
    case SYNC:
        if (dt > 176) break;
        if (!edge) return NONE;
        if (dt < 144) break;
        d->phase = GAP;
        d->bits = 0;
        memset(d->bytes, 0, sizeof d->bytes);
        return NONE;
    case GAP:
        if (dt > 50) break;
        if (!edge) return NONE;
        if (dt < 30) break;
        d->phase = BIT_HIGH;
        return NONE;
    case BIT_HIGH:
        if (dt > 90) break;
        if (!edge) return NONE;
        if (dt < 30 || (dt > 50 && dt < 70)) break;
        d->bytes[d->bits / 8] |= (dt >= 70) << (7 - d->bits % 8);
        d->phase = ++d->bits == 64 ? TRAILER : GAP;
        return NONE;
    case TRAILER:
        if (edge) break;
        if (dt < 200) return NONE;
        d->phase = IDLE;
        if (crc8(d->bytes, 7) != d->bytes[7]) return BAD_CRC;
        if (memcmp(d->bytes, "M-AC\x01", 5)) return UNKNOWN;
        if (d->bytes[5] == 0x81) return INFO;
        if (d->bytes[5] != 1) return UNKNOWN;
        return PROBE;
    }
    d->phase = IDLE;
    return TIMING;
}

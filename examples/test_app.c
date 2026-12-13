// SPDX-License-Identifier: CC0-1.0
// Portable FM-1 side of the bench v1 query. Byte arrays only. No GPIO.
#include <assert.h>
#include <stdio.h>
#include "decode.h"

static void query(uint8_t id, uint8_t out[8]) {
    memcpy(out, "M-AC", 4);
    out[4] = 1;
    out[5] = 0x81;
    out[6] = id;
    out[7] = crc8(out, 7);
}

// Only the RP2040 bench model (1) is defined so far. A match does not grant
// bus ownership. Unknown hardware and missing capabilities use the local path.
static bool supports_bulk(const uint8_t *reply, size_t len, uint8_t id) {
    if (len != 8 || memcmp(reply, "M!", 2) != 0 || reply[2] != 1 ||
        reply[3] != id || reply[4] != 1 || crc8(reply, 7) != reply[7])
        return false;
    unsigned services = ((unsigned)reply[5] << 8) | reply[6];
    return (services & 3) == 3;
}

int main(void) {
    uint8_t request[8], reply[8] = {'M', '!', 1, 0xb7, 1, 0, 3, 0};
    query(0xb7, request);
    printf("INFO request");
    for (unsigned i = 0; i < 8; ++i) printf(" %02x", request[i]);
    puts("");
    reply[7] = crc8(reply, 7);
    assert(supports_bulk(reply, 8, request[6]));
    assert(!supports_bulk(NULL, 0, request[6]));
    assert(!supports_bulk(reply, 7, request[6]));
    assert(!supports_bulk(reply, 8, 0xb6));
    reply[7] ^= 1;
    assert(!supports_bulk(reply, 8, request[6]));
    reply[6] = 1;
    reply[7] = crc8(reply, 7);
    assert(!supports_bulk(reply, 8, request[6]));
    reply[4] = 0xff;
    reply[6] = 3;
    reply[7] = crc8(reply, 7);
    assert(!supports_bulk(reply, 8, request[6]));
    puts("PASS: optional bulk service and local fallback");
}

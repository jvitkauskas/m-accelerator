// SPDX-License-Identifier: CC0-1.0
// Query-specific PC8 turnaround. GP5 can only sink current or float.
// The sense build checks the handoff without ever enabling its output.
enum { ACK = 5, CELL_US = 100 };
static unsigned queries, released, sent, aborts, bad_idle;

static inline bool conflict(void) {
    return (pio0->irq & 3) || gpio_get(SCK) || gpio_get(CS);
}

#ifndef SERVICE_MASK
#define SERVICE_MASK 1
#endif

#if REPLY_MODE == 2
static bool send_info(uint32_t go, uint8_t id) {
    // M!, wire version, echoed ID, RP2040, service bits, CRC.
    uint8_t bytes[] = {'M','!',1,id,1,SERVICE_MASK >> 8,SERVICE_MASK & 255,0};
    bytes[7] = crc8(bytes, 7);
    // Idle for one cell, start low, 64 data bits, then release for stop.
    for (unsigned slot = 0; slot < 66; ++slot) {
        bool high = !slot || (slot >= 2 &&
            (bytes[(slot-2)/8] & (128u >> ((slot-2)%8))));
        if (conflict() || !gpio_get(MOSI)) return false;
        gpio_set_dir(ACK, high ? GPIO_IN : GPIO_OUT);
        uint32_t end = (slot+1)*CELL_US;
        while (time_us_32()-go < end) {
            if (conflict() || !gpio_get(MOSI)) return false;
        }
        // A low that cannot pull the line down, or a stuck low, aborts.
        if (gpio_get(ACK) != high) return false;
    }
    return true;
}
#endif

static void turnaround(uint8_t id) {
    ++queries;
    // At recognition, PC8 must still be low. The FM-1 then releases
    // PC8 to input with pull-up and explicitly grants a reply via MOSI.
    if (gpio_get(ACK) || gpio_get(MOSI) || conflict()) { ++bad_idle; return; }
    uint32_t start = time_us_32(), low = start;
    while (time_us_32()-start < 500) {
        if (conflict()) break;
        uint32_t now = time_us_32();
        if (!gpio_get(ACK)) low = now;
        if (!gpio_get(MOSI)) continue;
        if (now-low < 50 || now-start < 150) break;
        ++released;
#if REPLY_MODE == 2
        bool ok = send_info(now, id);
        gpio_set_dir(ACK, GPIO_IN);
        if (ok) ++sent; else ++aborts;
#else
        (void)id;
#endif
        return;
    }
    ++aborts;
}

# Protocol experiments

The desktop examples use a C11 compiler and a shell. The board example is a **passive listener only**. All three native tests run without a Pico, an FM-1 or external libraries.

```sh
git clone https://github.com/jvitkauskas/m-accelerator.git
cd m-accelerator
./examples/test.sh
```

- [test_app.c](test_app.c) builds an information request and exercises local fallback on silence, a stale ID, a bad CRC or missing capabilities. Change the simulated service mask to see how an app can select its local path.
- [test_decode.c](test_decode.c) feeds timed pulses to [the decoder](decode.h). It covers all request IDs, timing windows, timer wrap, single-bit corruption and vetoes from other bus traffic.
- [test_reply.c](test_reply.c) simulates line release, reply grant and interruption using [the wired Pico 1 reply routine](reply.h). The GP5 constant and model byte in that file belong to the old fixture. **Do not connect this responder to D0.1.** GP5 is now LCD select. D0.1 would reply on GP12.

## Listen on a D0.1 prototype

[listener/main.c](listener/main.c) is a new port of the passive detector for the Pimoroni Pico Plus 2. It builds for RAM with Pico SDK 2.2.0. It has not been run on the board. It never grants ownership, drives a J12 line, replies, mounts a card or plays audio.

Set `PICO_SDK_PATH` to a local [Pico SDK](https://github.com/raspberrypi/pico-sdk) checkout. Use CMake, Ninja, Arm GNU tools and picotool. From the repository root run

```sh
cmake -S examples/listener -B .build/listener -G Ninja -DPICO_NO_PICOTOOL=1 -DCMAKE_BUILD_TYPE=Release
cmake --build .build/listener
arm-none-eabi-readelf -l .build/listener/listener.elf
```

Check that the LOAD segments are in SRAM. Complete the [bypass checks](../docs/bring-up.md) first. Disconnect both USB supplies and the battery before moving jumpers. Use JP1 and JP4 closed, JP2 and JP3 open. Leave the card out for the first observation. Leave Qw/ST empty. Confirm module orientation. Start the intended module in BOOTSEL with no other BOOTSEL devices attached.

```sh
picotool load -v -x .build/listener/listener.elf
```

The LED stays on during a 20-second observation. GP14 stays low. GP13 connects the tap for the observation, then disconnects it. Start ordinary FM-1 activity during that window. Two PIO state machines latch activity on CS and SCK between CPU polls. A polling gap over 10 µs vetoes the candidate.

Afterwards, **one repeated blink** means no recognized packet. **Two** mean at least one valid PROBE or INFO. The `report` symbol holds counters for SWD inspection. With ordinary firmware a match is worth investigating. No match could also mean the tap is disconnected. Confirm activity independently. Resetting the module ends the RAM test and can restart any firmware stored in flash.

## Wired v1 discovery format

This is a record of what worked on the isolated Pico 1 fixture. No permanent model ID or takeover command exists for D0.1. **Do not start SPI bulk transfers after discovery on the carrier.** The wired fixture physically isolated both peripherals. D0.1 requires a separate handoff.

Finish existing transactions. Hold PC7 and PC9 low to deselect the card and avoid clocking the LCD. Hold PC10 low for at least 1 ms. Send a 160 µs high sync on PC10, followed by 64 bits, most significant bit first. Each bit starts with a 40 µs low, then a 40 µs high for zero or an 80 µs high for one. The bench sender holds low for 300 µs after the last bit.

| Bytes | Request | Reply |
|---|---|---|
| 0–1 | ASCII `M-` | ASCII `M!` |
| 2–3 | ASCII `AC` | Version 1, echoed request ID |
| 4 | Version 1 | Model 1 for the wired RP2040 |
| 5–6 | Opcode then request ID | Big-endian service mask, bit 0 discovery and bit 1 bulk |
| 7 | CRC-8 over bytes 0–6 | Same CRC rule |

CRC-8 uses polynomial 0x07, initial value zero, no reflection or final XOR. The receiver accepts sync at 144–176 µs, short intervals at 30–50 µs, long highs at 70–90 µs and a low trailer of at least 200 µs. A high on CS or SCK cancels a candidate. Opcode 0x01 is passive. Opcode 0x81 requests information. For ID 0xb7 the request is `4d 2d 41 43 01 81 b7 33`.

For INFO, the host holds PC8 low through the trailer, releases it with a pull-up, waits 120 µs, checks high and raises PC10 to grant the reply. The receiver must observe low at recognition, then at least 50 µs high on PC8 and a grant 150–500 µs after recognition. It only sinks current or releases the line. CS or SCK activity or a withdrawn grant cancels the reply. The 100 µs cells are one idle high, one low start, 64 data bits MSB first, then a released stop. The host samples at cell centres. Silence means fallback.

## Wired bulk format

On the isolated fixture the host sent an INFO request with ID 0xb7 and checked model 1 and mask 3. The host clocked eight-byte commands, keeping PC7 low. A header held `0xb7, op, sequence, offset_hi, offset_lo, count_hi, count_lo, crc8`. The sequence started at zero and wrapped at 256. Word offsets and counts were big-endian with four bytes per word. Operations were finish (0), echo the header (1), write (2) and read (3).

Each data transfer covered 1–1,024 words within a 32,768-word bank. The host waited 10 µs before payload and 5 µs after. The test used separate transmit and receive rates. The Pico drove push-pull only for requested SPI replies. The host verified writes by reading back. There was no per-write acknowledgement or payload CRC. A production protocol still needs explicit ownership, bounded retries and recovery from interrupted transfers.

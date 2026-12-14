# D0.2 carrier design

**Unbuilt prototype for an open FM-1.** The [KiCad 9 project](fm1-pim724.kicad_pro) and [routed board](fm1-pim724.kicad_pcb) are the design source. The project includes the custom module and m-card connector footprints. Install the standard KiCad 9 footprint libraries as well. There is no separate schematic or schematic-to-board comparison. See the [complete pad and net list](nets.csv) and [40-pin module map](pins.csv).

## Signal paths

```mermaid
flowchart LR
    H["FM-1 J12 via J5"] <-->|"lines 2 to 5"| T["U6 host tap"]
    T <-->|"GP1, 2, 3, 12"| P["U8 Pico Plus 2"]
    H -->|"bypass"| L["U4 LCD switch"]
    H <-->|"bypass via R15 to R17 and select"| S["U5 SD switch"]
    P <-->|"GP16 to GP18"| M["J11 optional I2S mic"]
    P -->|"GP4 to GP7"| L
    P <-->|"GP8 to GP11"| S
    L --> D["J6 display"]
    S <-->|"data and clock"| C["J7 microSD"]
    S -->|"select"| I["U7 inverter"]
    I --> C
```

The [TMUX1574 switches](https://www.ti.com/product/TMUX1574) run from J12. R25 and R26 select the host side of U4 and U5 by default. Q1 and R28 keep U6 disabled until GP13 requests the tap. The Pico can observe incoming signals through U6 while the host still owns its peripherals. U6 is bidirectional, so the firmware must keep its host pins released when listening.

| J12 cable line | FM-1 | Bypass function | Proposed use after handoff |
|---|---|---|---|
| 2 | PC8 | LCD D/C and SD data out | GP12 returns replies through R14 |
| 3 | PC7 | Low selects LCD, high selects SD via U7 | GP2 returns S/PDIF through R12 |
| 4 | PC9 | SPI clock | GP1 receives host clock through R11 |
| 5 | PC10 | SPI MOSI | GP3 receives commands and samples through R13 |

Lines 1 and 10 are ground. Line 7 supplies 3.3 V. Lines 6, 8 and 9 pass through to the display. On J5 and J6, **cable line n maps to footprint pad 11 − n**. The white 1 on the PCB identifies cable line 1.

## Links and test pads

| Link | Closed | Open |
|---|---|---|
| JP1, SD I | Powers card and U7. Use a soldered link for normal operation. | Remove the card before powering up. Signal pins could otherwise feed the card. |
| JP2, LCD | GP14 can route U4 to the Pico | LCD stays on the FM-1 |
| JP3, SD | GP14 can route U5 to the Pico | Card stays on the FM-1 |
| JP4, TAP | GP13 can connect U6 to the host | Host tap disconnected |

With the USB-C edge at the top, J8 runs left to right from ground through cable lines 2, 3, 4 and 5. J9 runs down from ground through LCD D/C, CS, clock and MOSI. J10 runs down from ground through SD DO, active-high select **before U7**, clock and DI. Leave the pads bare for initial speed tests.

## Optional I2S microphone

J11 is an unpopulated 1×6, 2.54 mm through-hole header for an external **3.3 V I²S microphone breakout**. Leave J11 and JP5 empty for normal use. To add a mic later, solder a header or short wires and match signal names on the breakout. Pin order varies. A PDM or analog mic needs a different interface.

With the components facing you and USB-C at the top, **J11 starts at the bottom right**. Count upwards from the square GND pad. The adjacent selector JP5 has its square GND pad at the top.

| J11 | Board label | Breakout connection | Source or destination |
|---:|---|---|---|
| 1 | GND | GND | Common ground |
| 2 | 3V3 | 3.3 V supply input | Pico U8 pin 36, output to mic only |
| 3 | DAT | SD, DOUT or data out | GP16 input, U8 pin 21 |
| 4 | BCK | SCK or BCLK | GP17 output, U8 pin 22 |
| 5 | WS | WS, LRCLK or word select | GP18 output, U8 pin 24 |
| 6 | SEL | L/R or SEL, if required | JP5 centre pad, static channel selection |

**WS is a clock. SEL is a fixed logic level.** For a breakout with a selectable channel, connect its SEL input to J11 pin 6 and fit at most one shunt on JP5. Pins 1–2 tie SEL low and pins 2–3 tie it high. Check the breakout's documentation for the channel mapping. For example, [Adafruit's SPH0645 board](https://learn.adafruit.com/adafruit-i2s-mems-microphone-breakout/pinouts) defaults to left with SEL low. If the breakout already sets the channel, leave J11 pin 6 disconnected and JP5 open. Never override a hardwired strap or leave a required select input floating.

Power the breakout only from J11 pin 2. Do not feed voltage into J11 or connect it to the FM-1 supply. Disconnect both USB supplies and the battery before changing wiring or jumpers. Keep the leads short and the acoustic port clear. See [microphone checks](../docs/bring-up.md#optional-microphone-checks) before use.

## Module and power

Use a non-wireless [PIM724](https://shop.pimoroni.com/products/pimoroni-pico-plus-2). USB-C powers the module. J12 powers the switches, LCD and card. Grounds are common. U8 pin 36 supplies J11 and JP5 only. U8 pins 33–35, 37 and 39–40 have no carrier connection. Never join the two 3.3 V rails. Check for backfeeding with each supply separately on the first assembled board.

| Module pins | Assignment |
|---|---|
| GP1, GP2, GP3, GP12 | Host link as above. Disable UART RX on GP1. |
| GP4, GP5, GP6, GP7 | LCD D/C, active-low select, SPI0 SCK and TX. Leave Qw/ST empty and disable its I²C functions. |
| GP8, GP9, GP10, GP11 | SD SPI1 RX, active-high select, SCK and TX. GP9 low deselects the card. |
| GP13, GP14 | Tap enable and ownership. Low at startup. |
| GP16, GP17, GP18 | Optional microphone data in, bit clock out and word select out. |
| GP25, GP45, GP47 | On-module LED, user switch and PSRAM select. Reserve GP47. |

See the manufacturer's [pinout](https://cdn.shopify.com/s/files/1/0174/1800/files/ppico_plus_2_pinout_diagram.pdf?v=1723557334), [mechanical drawing](https://cdn.shopify.com/s/files/1/0174/1800/files/pimoroni-pico-plus-2-mechanical-diagram.pdf?v=1725452657), [schematic](https://cdn.shopify.com/s/files/1/0174/1800/files/Pimoroni_Pico_Plus_2_Schematic.pdf?v=1724926880) and the [Pico SDK board header](https://github.com/raspberrypi/pico-sdk/blob/master/src/boards/include/boards/pimoroni_pico_plus2_rp2350.h).

## What changed since D0

D0.2 adds a 5 mm strip to the right of the [75 × 51 mm D0.1 board](https://github.com/jvitkauskas/m-accelerator/tree/c2005ec0e5ffe90c7da214f72d39393e8fdf325e) for J11 and JP5. The original component positions and signal routes stay in place. On D0.1 the same signals are accessible directly at the U8 pads listed above, with ground at U8 pin 23 and channel selection on the breakout.

D0.1 keeps D0's copper. It corrects the SP/CE location in the underside drawing, identifies the revision on the silkscreen and changes four 10 kΩ pull-downs. Pimoroni has shipped A2 silicon. [RP2350-E9](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf) can keep a released input high on affected parts. The external pull-down workaround calls for 8.2 kΩ or less.

| Part | D0.1 and D0.2 | Purpose |
|---|---|---|
| R29 | [4.7 kΩ](https://jlcpcb.com/partdetail/C23162) | Pull down Q1's gate when GP13 releases the tap |
| R25 and R26 | [5.1 kΩ each](https://jlcpcb.com/partdetail/0603WAF5101T5E/C23186) | GP14 sees 6.1 kΩ including R27 with one ownership link fitted |
| R20 | [6.8 kΩ](https://jlcpcb.com/partdetail/0603WAF6801T5E/C23212) | Pull down the select line when U5 connects it to GP9 |

Keep output-only control pins GP9, GP13 and GP14 low before release. Disable their input buffers after [selecting the GPIO function](https://github.com/raspberrypi/pico-sdk/blob/master/src/rp2_common/hardware_gpio/gpio.c). Check GP12's idle level separately during open-drain replies.

## Ownership is a firmware responsibility

The following sequence is proposed and has **not** been implemented on D0.2. A discovery match alone must never switch the bus.

1. Keep GP14 low. Configure host pins as inputs without pulls before enabling GP13. Allow the FM-1 to finish transfers and unmount the card.
2. Agree on a handoff, stop SCK low, deselect the card and release PC7 and PC8 on the host. Preload LCD CS high, SD select low and both module clocks low.
3. With JP2 and JP3 both fitted, switch GP14 high. Confirm isolation and ownership before driving either return line. The Pico can now initialize the display and card separately.
4. To return, drain work and unmount storage. Stop audio and clocks, release both returns, and coordinate the transition back to GP14 low. Restore the host pin functions and reinitialize the peripherals.

A reset can reconnect the host mid-transfer. There is no hardware interlock for writes. Fitting only one ownership link is for static isolation checks with traffic stopped. Never run the enhanced link while either peripheral still sees the host lines.

[Assembly and export instructions](../fab/README.md) · [First power-up](../docs/bring-up.md)

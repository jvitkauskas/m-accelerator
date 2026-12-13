# D0.1 bring-up checklist

Keep the first tests read-only. Use a spare card with a backup. A module reset or USB disconnect while the Pico owns storage can reconnect the host in the middle of a write.

## Before power

- [ ] Disconnect the FM-1 battery and both USB supplies before moving any ribbon, module, card, probe or shunt. Support the board on an insulating surface.
- [ ] Compare the assembly against [the drawing](../fab/assembly.pdf). Inspect the fine-pitch sockets, confirm U6 orientation, check common ground and check for rail shorts. The module's 3.3 V rail and J12's 3.3 V rail must remain separate.
- [ ] With the module and ribbons out, check the pass-through connections and the [net list](../hardware/nets.csv). Socket pad 10 is cable line 1. Check for adjacent pin bridges.
- [ ] Close JP1 with a soldered link. **Never power the FM-1 with a card inserted and JP1 open.** U5 can pass signals into an unpowered card. Keep JP2–JP4 open.
- [ ] Check the same-side host cable from J12 to J5, contacts down at J5. Fit the LCD tail at J6, contacts up. Do not force the latches. Support U8 against USB cable strain.

## Prove bypass before enabling the Pico

1. Leave U8 empty. Boot the FM-1 with no card. Check the display at startup and during rapid screen changes. Stop on corruption or abnormal power draw.
2. With power disconnected, insert the spare card. Use an m-card-aware app or bootloader to read a known 256 MiB region with checksums. Establish the baseline with an original [m-card v1.1](https://github.com/jvitkauskas/m-card) using the same FM-1, cable and card. Confirm actual clock, CRC errors and retries. Stock display operation alone cannot establish SD compatibility.
3. Fit the module in the correct orientation. Verify supply isolation with each side powered separately before powering both. Test the module separately in BOOTSEL and check memory on the module before depending on PSRAM. Leave Qw/ST empty.
4. Repeat the read and display checks below. Power down between configurations. Start without probes. Attach an analyzer only for follow-up diagnosis so its loading does not affect the baseline.

| Configuration | JP1 | JP2 / JP3 | JP4 | Check at 8 and 12 MHz |
|---|---|---|---|---|
| Empty U8 | Closed | Open | Open | Baseline through the switches |
| U8 installed, USB disconnected | Closed | Open | Open | Compatibility without module power |
| U8 powered, tap off | Closed | Open | Open | Effects of module power |
| [Passive listener](../examples/README.md) running | Closed | Open | Closed | Tap loading and unexpected discovery matches |

The original m-card's 150 Ω SD return worked at 12 MHz where 220 Ω failed on the bench FM-1. On D0.1 the SD_CLK net alone is 27.7 mm versus 3.5 mm, with another 7.1 mm on LEG_CLK and [U5 capacitance](https://www.ti.com/product/TMUX1574). The switch and extra traces may reduce timing margin. Neither speed is guaranteed.

If 12 MHz fails, keep R15 at 150 Ω to limit contention. With power removed, try changing **R16** from 470 Ω to 220 Ω and then 150 Ω. A second 470 Ω in parallel with the original gives 235 Ω for a quick trial. A 220 Ω across the original alone gives about 150 Ω. Remove the previous parallel part before each change. Retest both speeds and command responses. An earlier clock edge can also reduce MOSI setup time.

## Later experiments

These require additional firmware. The included listener cannot take over either peripheral.

- Verify passive startup on different firmware builds. Check the idle level on PC8 and prove silence on corrupt queries before adding open-drain replies.
- With all supplies disconnected, add JP2 and JP3 together only after implementing [coordinated handoff](../hardware/README.md#ownership-is-a-firmware-responsibility). First verify that host traffic reaches neither peripheral during takeover. Exercise release and resets on read-only data.
- Check every PSRAM address before moving audio buffers there. Try muted digital audio with known samples, sequence numbers and fault counters before monitoring at low volume. Add real SD reads and display updates one at a time.

## Report a result

[Open an issue](https://github.com/jvitkauskas/m-accelerator/issues/new). Include failures and the last passing configuration.

```text
Board revision / assembly option / changes
FM-1 firmware, app and bootloader
Module, chip stepping if known, and USB power state
JP1 / JP2 / JP3 / JP4, cable length, probes attached
Card model and capacity, R15 / R16, actual SPI frequency
Bytes read, reference and observed checksums, retries and CRC faults
Display behaviour, listener counts, reset or release behaviour
Steps to reproduce, photos or traces if available
```

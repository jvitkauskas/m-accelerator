# Designing an FM-1 app for a coprocessor

Start with a working local app. Pick one operation that needs a large buffer, sustained card access or predictable timing. Give that operation to the Pico and keep the performance controls on the FM-1. If the service is absent, keep the local instrument playable.

The tables below describe experiments and proposals. There is no stable SDK, general plug-in loader or service registry yet.

## A sampler as a first app

1. The FM-1 offers a small local patch at startup. It checks for a compatible service once, outside the audio callback.
2. With a confirmed handoff, the Pico mounts the card read-only, indexes a sample bank and caches the attack of each note. It returns a bank identifier.
3. The FM-1 sends key changes and knob movements. A message such as `note_on(bank, note, velocity)` tells the Pico to start a voice. The Pico already has the sample data.
4. The Pico streams tails into ring buffers, mixes and pans voices, and returns stereo S/PDIF on PC7. The FM-1 receives the samples and routes them to its normal audio output. The Pico can draw the pressed keys on the LCD at the same time.
5. On exit, mute and drain audio, close files, unmount the card and negotiate release. The host reinitializes the display and card before using them again.

The call above illustrates the boundary between the two processors. No opcode has been assigned to it.

## Loading a companion program

**Design proposal.** Today developers can load the [passive listener](../examples/README.md#listen-on-a-d02-prototype) into Pico RAM over USB. The wired SRAM experiment transferred data. It did not launch code. The goal is to let users switch apps without connecting the Pico to a computer each time.

A small supervisor would boot from Pico flash, leave the FM-1 in bypass and wait for an explicit request. It would handle discovery, loading and recovery. An enhanced app would ship two executables, one for the FM-1 and one for the RP2350. They could travel together in a single package.

| Memory | Proposed use |
|---|---|
| Pico flash | Supervisor and shared drivers. A later version could cache companions by content hash. |
| On-chip SRAM | Running companion, stacks, time-critical DSP and DMA buffers. The supervisor must report how much space is available. |
| PSRAM | Large working data such as sample banks, delay lines and framebuffers. |

### Launch and exit

1. The FM-1 app or bootloader queries the supervisor for a compatible version, available memory and services. If the check fails, keep bypass selected and run the local app.
2. Before handing over the card, decide where the companion will come from. For **SPI upload**, the host must already have the image available independently of the card. For **SD loading**, the host identifies the file and unmounts the card so the Pico can read it after handoff.
3. Complete the [ownership handoff](../hardware/README.md#ownership-is-a-firmware-responsibility). The supervisor receives the image in chunks or reads it from SD. It checks the target, size, load range, entry point and integrity before starting the companion in SRAM.
4. On normal exit, stop DMA and audio, close files, release the shared lines and return to bypass. A failed launch after handoff also needs a confirmed release before the FM-1 can use the card again.

### Two execution modes under consideration

- **Managed.** The supervisor stays active and provides a versioned API for transport, audio, storage, display and memory allocation. A synth developer could supply a DSP routine while the supervisor handles the peripherals.
- **Bare metal.** A trusted companion could take over both cores, DMA and PIO for a custom workload. It would own bus coordination and shutdown too. A reset would restart the supervisor from flash. Resetting mid-write can still corrupt the card.

The package format, resource limits and recovery protocol are open questions. Direct USB loading would remain available for development and recovery.

## Other useful experiments

| Idea | Work on the FM-1 | Work on the Pico |
|---|---|---|
| Wavetable or FM synth | Sequence notes, edit a patch | Keep tables and voice state local, mix stereo audio |
| Delay or looper | Send blocks of audio and automation | Store the delay line or loop in PSRAM, process blocks and return audio |
| Large projects | Keep a hot working set and request pages | Cache patterns, undo history or sample chunks behind bounded handles |
| Display service | Send changed parameters and UI events | Draw dirty rectangles, meters or a waveform while SD reads continue |
| Microphone sampler | Arm recording, set levels and trigger playback | Capture [J11](../hardware/README.md#optional-i2s-microphone) with PIO and DMA. Buffer audio in PSRAM before writing to SD. |
| New I/O | Schedule events and choose a service | Use PIO for timed serial protocols on available module pins with suitable external hardware |

For example, 8 MiB could hold about 47.6 seconds of 44.1 kHz, stereo, 16-bit PCM if used entirely for audio. Actual loop capacity will be lower after reserving memory for queues and other services. An extra 16 MB of flash belongs to the Pico and would hold its own code and assets. The FM-1 program image and local RAM limits still apply.

## What the wired prototype did

The bench used a Pico 1, an FM-1, a separate SD reader and, for display tests, an electrically isolated LCD path. The pin assignments differ from D0.2. These measurements cover individual workloads.

| Experiment | Observation | Boundary |
|---|---|---|
| Discovery | 1,024 valid probes accepted and 1,024 invalid cases rejected in the timing sweep. A separate reply test validated 128 replies and 128 silent windows. | One wired setup. A stock v15 restart produced zero queries or replies in an 18.5 s observation. |
| Remote SRAM | 128 KiB bank, 8,654,848 bytes verified in each direction during the long run. | Separate write and read phases, 24 MHz out and 8 MHz back. No PSRAM or audio during this test. |
| Synthesis | A scripted run reached 27 simple oscillator voices including release tails. A live one-minute session recorded 133 presses with matching echoes. | The live session peaked at four voices. This says little about complex synthesis costs. |
| Sampler and display | Eight sample voices, real SD reads and incremental LCD drawing. A muted 8 MHz LCD run completed 3,072 audio blocks and all 66 display changes. | Mean single-key update time was 3.73 ms from a packet to completed LCD writes. Key scanning, panel scanout and analog latency were excluded. |
| Clocked effect | An 8 MHz SPI test sent 61,440 stereo frames through a cross-channel echo with sample checks. | Generated input, digital return. End-to-end analog latency is unmeasured. |

### Why block size matters

In the SRAM test the FM-1 wrote a 4 KiB block in about 1.64 ms and read it in 4.37 ms. A four-byte read still took 25 µs. A request per sample would consume more than the 22.7 µs available at 44.1 kHz. Batch transfers, prefetch pages, or ask the Pico to do the computation beside the data.

For DSP, a 48-frame block spans about 1.09 ms at 44.1 kHz. Budget for transfer, waiting, buffering, clock drift and the codec too. The wired echo sent packed 24-bit stereo samples over SPI and returned audio on a separate S/PDIF line. That path needs a clock strategy and underrun handling. General-purpose memory throughput cannot predict audio latency.

## Suggested app contract

This is a proposal for [m-apps](https://github.com/jvitkauskas/m-apps) and bootloader contributors. Only the [bench discovery and SRAM formats](../examples/README.md) have wire definitions.

```text
start local instrument
query once with a fresh request ID and a deadline
if version, model, ID, CRC or required services fail
    keep the local instrument and leave bypass selected
else
    quiesce the peripherals and negotiate ownership
    wait for confirmation before starting any enhanced traffic
    use bounded queues, sequence numbers and explicit deadlines
    drain outstanding work, release ownership and reinitialize
```

Unknown apps should start with the peripherals restored to the FM-1. A timeout after ownership changes is a different failure from a missing probe reply. Mute audio, stop host clocks and confirm a safe bus state before attempting recovery. Never mount a volume that the other side might still be writing.

Good first contributions include a host-side simulator for the handoff, PSRAM integrity tests, a measured audio clock recovery loop, or a read-only asset protocol with request IDs, bounds, payload checksums and backpressure. Propose the failure behavior alongside the happy path.

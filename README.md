# m-accelerator

An experimental coprocessor card for the **M-VAVE FM-1**. The idea is to keep playing existing instruments as usual, then let an app borrow a second processor, more memory and direct access to a microSD card when it needs them.

Imagine a sampler that starts a note from a cache, streams the rest from the card and mixes the voices on a Pico. The FM-1 scans the keys and plays the returned stereo signal through its own audio output. A hand-wired Pico 1 has already done this with a working display.

> **D0.2 is an unbuilt, untested development board.** This is an open-case experiment. Stock firmware compatibility through the switches, the physical fit and operation at 12 MHz still need testing. There is no complete accelerator firmware yet.

![KiCad render of the bare D0.2 carrier with the two ribbon sockets at top left, microSD at bottom left and module footprint on the right](docs/carrier.png)

| Start here | What you can do |
|---|---|
| [App developer guide](docs/apps.md) | Design a sampler, synth, effect or remote buffer service. See measurements from the wired prototype. |
| [Protocol and examples](examples/README.md) | Run three C tests on a computer or build a passive listener for the Pico Plus 2. |
| [Board design](hardware/README.md) | Trace J12 through the switches, check the pin map and open the KiCad 9 project. |
| [Make a prototype](fab/README.md) | Get matching Gerbers, drills, BOM, placement data and a printable fit check. |
| [Test a board](docs/bring-up.md) | Check bypass first and report results other builders can reproduce. |

## Optional microphone

D0.2 adds a [six-pin I²S microphone header and channel selector](hardware/README.md#optional-i2s-microphone) along the right edge. Leave both empty or wire a 3.3 V breakout later. The carrier is now 80 × 51 mm. Neither assembly option includes a microphone. Recording firmware is still to be written.

## How it would work

The board plugs between the FM-1's J12 display connector and its LCD. It incorporates the microSD slot from [m-card](https://github.com/jvitkauskas/m-card). The design goal is to preserve the stock display path and the existing m-card interface for firmware that supports it. Stock firmware gains no SD features automatically.

**On startup**, hardware pull-downs select the FM-1. The module can be absent or have its USB disconnected. The first experiment is to prove that the display and card still work in this state.

**When an app opts in**, it can ask what the module supports. The proposed next step is an explicit handoff while the display and card are idle. The Pico would then run the display and card on separate SPI controllers. That frees the four host lines for commands, data and digital audio. The FM-1 keeps its keys, controls, codec and audio output.

**When the app exits**, both sides must stop transfers, release the shared pins and restore normal peripheral access. Discovery alone never authorizes switching. A reset during a write can corrupt the card.

## One Pico installation, many apps

The proposal is to install a small **supervisor** in Pico flash once. It would play a role similar to m-bootloader on the FM-1. Each FM-1 app could ship its own Pico companion program, which the supervisor would load into SRAM at launch. Switching from a sampler to a synth would replace the running companion without reflashing the Pico.

The loader and app format are still open for design. See [how companion programs could run](docs/apps.md#loading-a-companion-program) for the proposed SPI and SD loading paths, shared services and bare-metal option.

## Why a Pico Plus 2?

D0.2 uses the non-wireless [Pimoroni Pico Plus 2, PIM724](https://shop.pimoroni.com/products/pimoroni-pico-plus-2) on raised sockets. Its RP2350B, 16 MB flash, 8 MB PSRAM, USB-C and programmable I/O give developers room to experiment without assembling the processor and memory themselves. The module needs separate USB power for enhanced operation.

The FM-1 talks to the module over a serial link. Apps can ask it to process a block or play a voice. They cannot directly dereference its memory. Keeping large data on the module makes small commands useful.

## What has actually run?

On a wired **Pico 1 with manually separated buses**, we tested an eight-voice SD sampler, live LCD updates, stereo audio return, a clocked echo effect, optional discovery and a 128 KiB remote SRAM bank. These were separate experiments. The switches and PSRAM on D0.2 have yet to be exercised. [Results and limits](docs/apps.md#what-the-wired-prototype-did)

## Join in

Try the [desktop examples](examples/README.md), review a signal path or print [page 2 of the assembly drawing](fab/assembly.pdf) to check ribbon reach before ordering. The first useful hardware report is an ordinary FM-1 running its display and reading a known card with the Pico unplugged. [Open an issue](https://github.com/jvitkauskas/m-accelerator/issues/new) with your setup, logs and failures. Pull requests are welcome.

The hardware, documentation, examples and tools in this project are dedicated to the public domain under [CC0 1.0](LICENSE). External tools, libraries and manufacturers' documents retain their own licenses.

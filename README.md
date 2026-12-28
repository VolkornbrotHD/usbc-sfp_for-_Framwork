# OpenSFP-USB rev2

Open-hardware USB-C to SFP+ network adapter: a Gowin GW5AT-15 FPGA terminates USB 3 on its own SerDes lanes and drives an SFP+ cage at 10.3125 Gbps, with an RP2040 as management MCU (JTAG probe, config-flash updater, SFP I2C, console).

## This fork: Framework Expansion Card version

This fork adapts the design to a card for the Framework Laptop 13 expansion bay: one 0.8 mm, six-layer board with a USB-C plug and an SFP+ cage, in a case printed from the same outline. Folder: `hardware/framework_card/`.

**Status (2026-12-28): the board is wired (second wiring, commits 89985d7 and b92c08f) and the case is drafted. Nobody has reviewed the board, there are no order files, and nothing has been built or tested on hardware. Do not order it.** Known open issues, including 21 non-ground vias left in the SFP+ cage's keep-out outside its metal, are listed in the handoff: [hardware/framework_card/HANDOFF.md](hardware/framework_card/HANDOFF.md). The card's own notes are in [hardware/framework_card/README.md](hardware/framework_card/README.md).

## Upstream rev2 design

**Status of the rev2 design (2026-12-16): design and software phase. No board has been ordered or built.** Nothing below is measured on hardware. Rev A is intended as the test platform.

## What it is

- Host sees a standard USB CDC-NCM network adapter (driverless on Linux, Windows 10/11, macOS; Linux is the only one checked in simulation so far, and not yet).
- SFP+ side: 10GBASE-R, plus 1000BASE-X for 1G optics.
- Supported modules: SFF-8472 power class up to 1.5 W (SR/LR optics, passive DAC, 1G SX/LX). Others are refused and `opensfp-ctl` says why.
- Bus powered; default budget 4.5 W (900 mA at 5 V) unless the host advertises more.
- Everything in the FPGA image is open source except vendor-generated SerDes/PLL configuration values. The build uses the closed Gowin EDA tool (free licence, node-locked); no encrypted Gowin IP is used.

## Throughput (honest numbers)

| | USB link | SFP+ link | Expected real throughput | Source |
|---|---|---|---|---|
| **Rev A (GW5AT-15)** | USB 3.2 Gen 1 (5 Gbps) | 10G | **about 3.2 Gbps** | design spec section 2; unmeasured |
| Gen 2 | USB 3.2 Gen 2 | 10G | not on rev A: the datapath does not fit GW5AT-15 | spec section 2: synthesis of Gen 2 needs 46,895 to 55,664 LUT vs 15,120 available |
| Scale-up board (GW5AST-138) | Gen 2 | 10G | target only, not designed | spec section 2 |

The FPGA fit is the main open gate: the Gen 1 datapath synthesised at 20,394 LUT / 46 BSRAM before area reduction, against 15,120 LUT / 35 BSRAM on the device. The target is at most 13,500 LUT and 35 BSRAM with timing met. See `docs/ARCHITECTURE.md` for gate status.

## Repository

| Path | Contents |
|---|---|
| `hardware/rev2/` | KiCad project, verified symbol/footprint library, fab outputs (Plan 02) |
| `hardware/framework_card/` | This fork's Framework card version: one board, wired, plus enclosure; see `HANDOFF.md` there |
| `fpga/rev2/`, `fpga/gowin_serdes/` | gateware and the TOML-to-CSR SerDes flow (Plan 01) |
| `firmware/rp2040/` | RP2040 management firmware, host unit tests (Plan 03) |
| `software/opensfp-ctl/` | Rust host CLI |
| `sim/` | USB/IP server and gateware-in-the-loop harness for the real Linux `cdc_ncm` driver |
| `docs/` | `ARCHITECTURE.md`, `BRINGUP.md`, `REV1_POSTMORTEM.md`, owner action list |
| `docs/superpowers/` | spec and implementation plans |
| `tools/` | bootstrap scripts, CI, stock/pricing tools, bring-up scripts |

rev1 (FX20 + ECP5 + TLK10232) was abandoned as unorderable; it is kept only at git tag `rev1-final`. See `docs/REV1_POSTMORTEM.md`.

## Build and test

```
make bootstrap     # clone pinned third-party sources, create .venv, install RP2040 toolchain
make test          # no root, no hardware: prints one [tag] PASS/FAIL/SKIP line per subsystem
CI_STRICT=1 bash tools/ci.sh   # fail on any SKIP (a SKIP means "not verified")
sudo make kernel-test          # needs root and the vhci-hcd kernel module
make all           # test + Gowin bitstream + UF2 + fab outputs + release CLI (needs licence)
```

A subsystem missing from the tree prints `SKIP` and is never counted as a pass.

## Host CLI

```
opensfp-ctl status            # firmware/FPGA/SFP state, ctrl_id, update image state
opensfp-ctl sfp info|ddm|tx on|tx off
opensfp-ctl fpga status|reconfig|power on|power off
opensfp-ctl stats             # FPGA usb_*/eth_* counters
opensfp-ctl reg read|write <name|addr> ...
opensfp-ctl flash write <file.fs|file.bin> [--golden] ; flash verify
```

Add `--json` for machine output, `--serial S` with several boards attached, `--mock` for a firmware emulation. On Linux install the udev rule: `sudo cp software/opensfp-ctl/udev/99-opensfp.rules /etc/udev/rules.d/`.

## USB identities

`1209:F1BE` (NCM, "fibre") and `1209:F1A5` (management, "flash") are requested from pid.codes in [pidcodes#1467](https://github.com/pidcodes/pidcodes.github.com/pull/1467) (pending review).

## Licences

Hardware CERN-OHL-S-2.0. Gateware, firmware, software and scripts MIT. Third-party code keeps its own licence: `THIRD_PARTY.md`.

Licence texts:

- `LICENSE`: scope split and MIT text
- `LICENSES/CERN-OHL-S-2.0.txt`: CERN-OHL-S-2.0, full text
- `LICENSES/BSD-2-Clause.txt`: for `fpga/rev2/ip/usb3_dpp.py` and `fpga/rev2/ip/usb3_coding.py`
- `LICENSES/BSD-3-Clause.txt`: for `firmware/rp2040/pico_sdk_import.cmake`

## Modification notice (2026-12-28)

This repository is a modified fork, dated 2026-12-28, of the upstream project by nicko170:

- Upstream source: https://github.com/nicko170/usbc-sfp (original author: nicko170)
- Source of this fork: https://github.com/VolkornbrotHD/usbc-sfp_for-_Framwork
- Copyright: the upstream copyright lines in `LICENSE` and in the file headers are unchanged. Changes in this fork: Copyright (c) 2026 VolkornbrotHD

The design is untested. It has not been built, measured or verified on hardware, and it comes with no warranty, as stated in the licences (`LICENSE`, `LICENSES/CERN-OHL-S-2.0.txt`).

This project is not affiliated with, sponsored by or endorsed by Framework Computer Inc.

The changes in this fork were mainly made by AI: Claude, by Anthropic.

## Source location for anyone passing on boards

Boards built from these designs are covered by CERN-OHL-S-2.0. Anyone passing on boards should keep this reference with the product: the source is at https://github.com/VolkornbrotHD/usbc-sfp_for-_Framwork (fork), and upstream at https://github.com/nicko170/usbc-sfp.

## Credits: Framework Expansion Card

The board outline inside the laptop follows Framework's `ExpansionCard.scad` (Parametric Expansion Card, (c) 2021 by Nirav Patel at Framework Computer LLC), which is licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source: https://github.com/FrameworkComputer/ExpansionCards (`Mechanical/OpenSCAD/ExpansionCard.scad`), licence: https://github.com/FrameworkComputer/ExpansionCards/blob/main/LICENSE. This fork's outline is modified from that file. No copy of the Framework file is included in this repository.

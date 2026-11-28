# ADE7880 Three-Phase Power Meter

This repository contains the first hardware revision of an Altium Designer
power-meter module based on the Analog Devices ADE7880. The board conditions
the voltage and current signals from a three-phase AC system and passes them
to the ADE7880 for metering. The IC calculates RMS voltage and current,
active and apparent power, fundamental reactive power, power factor, and
energy. It also supports harmonic measurements. [ADE7880 product documentation](https://www.analog.com/en/products/ade7880.html)

## Hardware overview

- Each phase uses a current transformer (CT) and a voltage transformer (PT).
  Burden resistors, voltage dividers, and filters condition the signals before
  they reach the ADE7880 inputs. A separate CT senses neutral current.
- The schematic exposes SPI, reset, and interrupt signals for a host controller.
  The host configures the meter and reads its measurement registers.
- The hardware review covers input filtering, CT burden and range, phase error,
  and calibration considerations. The CT ratio and the board's final operating
  range require verification. [Persian hardware review](docs/ade7880-review/README.md)

![Phase 1 current and voltage sensing circuits from the Altium schematic](docs/images/high-resolution.PNG)

## Open in Altium Designer

Clone the repository and open [modules.PrjPcb](altium/modules/modules.PrjPcb).
The project already includes both schematic sheets and the PCB layout.

| Design file | Contents |
| --- | --- |
| [main.SchDoc](altium/modules/SCHs/main.SchDoc) | Main project schematic sheet |
| [PowerMeter.SchDoc](altium/modules/SCHs/PowerMeter.SchDoc) | Power-meter circuit and interfaces |
| [PowerMeter.PcbDoc](altium/modules/PCBs/PowerMeter.PcbDoc) | Board layout |

The project references local `.IntLib` files in an external `altium_libraries`
directory. Those libraries are outside this checkout and may be required to
update symbols or footprints from their sources or recompile the project on a
different workstation. The PCB and schematic documents are included above.

## Documentation

- [Component datasheets and manufacturer links](datasheets/README.md)
- [Persian hardware review PDF](docs/ade7880-review/report.pdf)
- [ADE7880 evaluation guide (UG-356)](https://www.analog.com/media/en/technical-documentation/user-guides/UG-356.pdf)
- [Three-phase meter calibration (AN-1171)](https://www.analog.com/en/resources/app-notes/an-1171.html)

## License

Copyright (c) 2026 Alireza Khajehvandi. All rights reserved. Use of the original
design and documentation requires prior written permission and attribution
under the terms in the license. Third-party documents are governed by their
respective publishers' terms. [Repository license](LICENSE)

Contact the owner for permission. [Alireza Khajehvandi on GitHub](https://github.com/alirezaaies)

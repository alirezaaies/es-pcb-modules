# es-pcb-modules

Personal Altium Designer project for reusable PCB modules, including sensor
interfaces and modules intended for a motherboard. Modules may be independent
boards or schematic sheets used within a larger hierarchical design.

- `altium/modules/modules.PrjPcb`: current Altium project.
- `altium/modules/SCHs/`: schematic sheets.
- `altium/modules/PCBs/`: PCB layouts (currently empty).
- `datasheets/`: component reference documents (currently empty).

Open `altium/modules/modules.PrjPcb` in Altium Designer. Before the first design
commit, add the existing `SCHs/main.SchDoc` to the project from within Altium
and save it; the current project file does not list any design documents.
Keep project references relative and include required local libraries and 3D
models so the design can be opened on another computer. Record the Altium
version used when design work begins.

Local history, previews, temporary files, and generated output folders are
excluded by `.gitignore`. Empty directories are not stored by Git.

Copyright (c) 2026 Alireza Khajehvandi ([@alirezaaies](https://github.com/alirezaaies)).
All rights reserved. Use requires the owner's prior written permission and
attribution to the owner and [original repository](https://github.com/alirezaaies/es-pcb-modules).
Attribution alone does not grant permission. Request permission through the
owner's GitHub profile. See [LICENSE](LICENSE) for the full terms.

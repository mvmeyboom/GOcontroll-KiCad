# GOcontroll KiCad library

Symbols, footprints, 3D models, design blocks and the drawing sheet used for GOcontroll hardware
(Moduline M2 / L5 and modules). Made for KiCad 10; KiCad 9 also works.

| Folder | Contents | Path variable |
|---|---|---|
| `symbols/` | Symbol libraries `GO_<category>`, see [Symbol libraries](#symbol-libraries) | `GOCONTROLL_SYMBOL_DIR` |
| `footprints/` | Footprint library `GOcontroll.pretty` | `GOCONTROLL_FOOTPRINT_DIR` |
| `3dmodels/` | STEP / WRL models used by the footprints | `GOCONTROLL_3DMODEL_DIR` |
| `design_blocks/` | Design block library `GOcontroll.kicad_blocks` | `GOCONTROLL_DESIGN_BLOCK_DIR` |
| `template/` | Drawing sheet `GOcontroll.kicad_wks` | `GOCONTROLL_TEMPLATE_DIR` |
| `datasheets/` | Notes on selected parts | – |

Footprints and symbols refer to these folders only through the path variables, so the repository
can be cloned anywhere.

## Installation

1. Clone this repository.
2. Start KiCad 10 once so it creates its settings and default library tables, then **close KiCad**.
3. Run the setup script:
   - **Windows:** double-click `setup_kicad.cmd` (uses the Python that ships with KiCad).
   - **macOS / Linux:** `python3 tools/setup_kicad.py`
4. Start KiCad. The GOcontroll libraries appear in the symbol, footprint and design block choosers.

The script sets the five `GOCONTROLL_*` path variables to the folders of this clone and adds every
library found in `symbols/`, `footprints/` and `design_blocks/` to the global library tables. It
only adds or updates GOcontroll entries, removes entries for GOcontroll libraries that no longer
exist (such as the former `GOcontroll` symbol library), keeps a backup of every file it changes
(`*.gocontroll-backup`) and can be run again at any time, for example after moving the clone or
after a new library file was added.

Options:

```
python tools/setup_kicad.py --dry-run            # show what would change, write nothing
python tools/setup_kicad.py --kicad-version 9.0  # set up KiCad 9 instead
python tools/setup_kicad.py --force              # run even if KiCad seems to be open
```

KiCad must be closed while the script runs: KiCad writes its settings back when it exits and would
undo the changes.

### Manual installation

If you prefer to do it by hand:

1. **Preferences → Configure Paths…** — add these variables, each pointing to the folder of this
   clone:
   `GOCONTROLL_3DMODEL_DIR` → `3dmodels`, `GOCONTROLL_FOOTPRINT_DIR` → `footprints`,
   `GOCONTROLL_SYMBOL_DIR` → `symbols`, `GOCONTROLL_TEMPLATE_DIR` → `template`,
   `GOCONTROLL_DESIGN_BLOCK_DIR` → `design_blocks`.
2. **Preferences → Manage Symbol Libraries…** — *Add Existing Library to Table*, select all
   `symbols/*.kicad_sym`.
3. **Preferences → Manage Footprint Libraries…** — add `footprints/GOcontroll.pretty`.
4. **Preferences → Manage Design Block Libraries…** — add `design_blocks/GOcontroll.kicad_blocks`.

After adding, replace the absolute folder in each library path with the matching `${GOCONTROLL_…}`
variable so the tables keep working when the clone moves.

## Symbol libraries

Symbols are grouped per category. There is no general `GOcontroll` symbol library any more; the
footprints stay in the single `GOcontroll` footprint library.

| Library | Contents |
|---|---|
| `GO_Audio` | Audio amplifiers, speaker |
| `GO_Capacitors` | Capacitors, supercapacitor |
| `GO_Connectors` | Connectors, SIM holder, Tag-Connect, EMC spring contact |
| `GO_Crystals` | Crystals and oscillators |
| `GO_Diodes` | TVS and ESD protection diodes |
| `GO_Drivers` | LED drivers, motor driver, gate driver |
| `GO_Inductors` | Inductors and ferrite beads |
| `GO_Interface` | CAN, USB hubs, Ethernet PHY, display bridges, level translators, isolators |
| `GO_MCU` | Microcontrollers (S32K, SPC58) |
| `GO_Misc` | Test point, tactile switch, RGB LED |
| `GO_Modules` | OSM, ESP32, LTE and Bluetooth modules, Raspberry Pi Zero |
| `GO_Power` | Regulators, buck / buck-boost converters, ideal diodes, eFuses, load switches, chargers, references, AC/DC module |
| `GO_Resistors` | Resistors and resistor networks |
| `GO_Sensors` | IMU, temperature sensor, current monitors, ADCs |
| `GO_Transformers` | Transformers |
| `GO_Transistors` | MOSFETs |

A new part goes into the library of its category; add a new `GO_<category>.kicad_sym` only when
none fits, and run the setup script again so it is registered.

## Design blocks

Reusable sub-circuits of the Moduline M2 / L5 (**Place → Design Block**). Each is placed as a
hierarchical sheet; give every instance its own reference range.

| Block | Circuit | Ports |
|---|---|---|
| `pol_buck_5v0` | TPS62903-Q1 POL buck, 5.0 V | VIN, EN, VOUT, PG |
| `pol_buck_3v3` | TPS62903-Q1 POL buck, 3.3 V | VIN, EN, VOUT, PG |
| `usb_vbus_switch` | TPS2041B-Q1 USB VBUS switch | IN, EN#, OUT, OC# |
| `can_transceiver` | TCAN1044AV-Q1 CAN-FD transceiver | TXD, RXD, STB, CAN_H, CAN_L |
| `module_slot` | GOcontroll module slot HSEC8-150 | IO1..IO13, INT, RESET, CS, 3V3, 5V |

## Drawing sheet

In **File → Page Settings…** (schematic and PCB) choose
`${GOCONTROLL_TEMPLATE_DIR}/GOcontroll.kicad_wks` as the drawing sheet. Besides the title block
fields it uses the text variables `${PRODUCT}`, `${PRODUCT_DESC}`, `${ARTICLE_NO}`, `${DOC_NO}` and
`${PCB_SPEC}`; set them per project in **File → Schematic Setup → Text Variables**.

## Adding parts

- Reference 3D models as `${GOCONTROLL_3DMODEL_DIR}/<file>.step`, never with an absolute path.
- A new symbol library file in `symbols/` (or footprint library in `footprints/`) is picked up by
  running the setup script again.

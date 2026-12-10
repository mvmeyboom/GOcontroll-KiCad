<div align="center">

# GOcontroll KiCad Library

**Symbols, footprints, 3D models, design blocks and the drawing sheet behind GOcontroll hardware:<br>
the Moduline M2, the Moduline L5 and their modules.**

![KiCad 10](https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white)
![Symbols](https://img.shields.io/badge/symbols-326-2E7D32)
![Footprints](https://img.shields.io/badge/footprints-330-2E7D32)
![3D models](https://img.shields.io/badge/3D%20models-280-2E7D32)
![Datasheets](https://img.shields.io/badge/datasheets-linked-0A7EA4)
![KiCost](https://img.shields.io/badge/BOM%20pricing-KiCost-0A7EA4)
![KLC](https://img.shields.io/badge/KLC-checked-0A7EA4)
![Platforms](https://img.shields.io/badge/setup-Windows%20%7C%20macOS%20%7C%20Linux-555555)

<img src="docs/images/showcase.png" alt="3D render of a selection of GOcontroll footprints and models: SUPERSEAL header, OSM module, Samtec HSEC8 edge connector, M12 connector, ESP32-C5 module, BGA, power inductors and USB-C" width="820">

<sub>Rendered with <code>kicad-cli</code> straight from this library: every part above is a footprint with its own 3D model.</sub>

[Quick start](#-quick-start) · [Updating a project](#-updating-an-older-project) · [BOM pricing](#-bom-pricing-with-kicost) · [What's inside](#-whats-inside) · [Symbol libraries](#-symbol-libraries) · [Design blocks](#-design-blocks) · [Conventions](#-conventions) · [Adding parts](#-adding-parts)

</div>

---

## ✨ Highlights

- **Ready to place.** Every symbol has a description, manufacturer, manufacturer part number and a
  datasheet link, and every one that belongs to a GOcontroll footprint is linked to it.
  The pins of all 205 linked symbols are checked against their footprint pads.
- **Organised by category.** Sixteen `GO_<category>` symbol libraries instead of one long list.
- **Real 3D.** 280 STEP / WRL models, with connector housings and contacts in their own colours.
- **Checked against the KiCad Library Conventions (KLC).** Pins on the 100 mil grid, KiCad 10
  native pin stacks, courtyards, footprint types, descriptions and keywords.
- **Installs in one step.** One script sets the path variables and registers every library.
- **Clone it anywhere.** All references go through `${GOCONTROLL_…}` path variables, never absolute
  paths.

## 🚀 Quick start

1. Clone this repository.
2. Start **KiCad 10** once so it creates its settings, then **close KiCad**.
3. Run the setup script:

   | Platform | Command |
   |---|---|
   | Windows | double-click **`setup_kicad.cmd`** (uses the Python that ships with KiCad) |
   | macOS / Linux | `python3 tools/setup_kicad.py` |

4. Start KiCad. The GOcontroll libraries appear in the symbol, footprint and design block choosers.

The script sets the five `GOCONTROLL_*` path variables to the folders of this clone and adds every
library in `symbols/`, `footprints/` and `design_blocks/` to the global library tables. It only
touches GOcontroll entries, removes entries for GOcontroll libraries that no longer exist, keeps a
backup of every file it changes (`*.gocontroll-backup`) and can be run again at any time, for
example after moving the clone or adding a library.

```bash
python tools/setup_kicad.py --dry-run   # show what would change, write nothing
python tools/setup_kicad.py --force     # run even if KiCad seems to be open
```

> [!IMPORTANT]
> Keep KiCad closed while the script runs: KiCad writes its settings back when it exits and would
> undo the changes.

> [!NOTE]
> The library files are in KiCad 10 format. KiCad 9 and older cannot open them.

<details>
<summary><b>Manual installation</b></summary>

1. **Preferences → Configure Paths…**: add these variables, each pointing to a folder of this clone:

   | Variable | Folder |
   |---|---|
   | `GOCONTROLL_SYMBOL_DIR` | `symbols` |
   | `GOCONTROLL_FOOTPRINT_DIR` | `footprints` |
   | `GOCONTROLL_3DMODEL_DIR` | `3dmodels` |
   | `GOCONTROLL_DESIGN_BLOCK_DIR` | `design_blocks` |
   | `GOCONTROLL_TEMPLATE_DIR` | `template` |

2. **Preferences → Manage Symbol Libraries…**: *Add Existing Library to Table*, select all
   `symbols/*.kicad_sym`.
3. **Preferences → Manage Footprint Libraries…**: add `footprints/GOcontroll.pretty`.
4. **Preferences → Manage Design Block Libraries…**: add `design_blocks/GOcontroll.kicad_blocks`.

Then replace the absolute folder in each library path with the matching `${GOCONTROLL_…}` variable,
so the tables keep working when the clone moves.

</details>

## 🔄 Updating an older project

Projects made with an older version of this library (the single `GOcontroll` symbol library, or
older symbol names) can be brought up to date in one step. Close the project in KiCad, then:

| Platform | Command |
|---|---|
| Windows | drag the project folder (or its `.kicad_pro`) onto **`update_project.cmd`** |
| macOS / Linux | `python3 tools/update_project.py path/to/project` |

```bash
python tools/update_project.py path/to/project --dry-run   # show what would change, write nothing
python tools/update_project.py project1 project2 ...       # several projects at once
```

What it does, in every schematic of the project:

- **Library references:** `GOcontroll:<part>` becomes `GO_<category>:<part>`, and renamed symbols
  get their new name (for example `0402 10kΩ` becomes `GO_Resistors:R_0402_10k`), from
  [`tools/symbol_renames.json`](tools/symbol_renames.json).
- **Refreshed symbols:** a symbol is refreshed from the library **only when every pin stays exactly
  where it was**, so no wire comes loose. Otherwise the project keeps its own copy of that symbol,
  and the report lists it.
- **Backup and check:** it saves a zip backup of the changed files in the project folder, then
  compares the netlist before and after with `kicad-cli`. If anything differs, it puts the backup
  back on its own.

> [!WARNING]
> For a symbol the report lists as *kept*, don't use **Update symbols from library** without
> checking its wiring and footprint pads first. The library version of that part was redrawn after
> the project was made.

Footprints need no update: the `GOcontroll` footprint library and its footprint names stayed the
same.

## 💶 BOM pricing with KiCost

Every library symbol carries `Manufacturer` and `Manufacturer Part Number`, the fields
[KiCost](https://github.com/hildogjr/KiCost) uses to look up live prices and stock at Mouser,
Digi-Key, Farnell, TME and others. A wrapper script turns one or more KiCad projects into a priced
spreadsheet in one step:

| Platform | Command |
|---|---|
| Windows | drag the project folder (or its `.kicad_pro`) onto **`kicost_bom.cmd`** |
| macOS / Linux | `python3 tools/kicost_bom.py path/to/project` |

```bash
python tools/kicost_bom.py path/to/project --check            # check the BOM only, no price lookup
python tools/kicost_bom.py control_board base_board -n 100    # one combined BOM for a complete product
python tools/kicost_bom.py path/to/project -- --include mouser digikey   # extra KiCost options after --
```

The result is `<project>_cost.xlsx` next to the project. In the spreadsheet you can change the board
quantity, and the price breaks follow.

KiCost needs some help with KiCad projects, so the script prepares the BOM first:

- **DNP and "exclude from BOM":** parts marked like this in KiCad are left out. KiCost itself does
  not read these flags and would price them.
- **One part number per part:** the script takes it from `Manufacturer Part Number` (or `MPN`,
  `part#`, `manf#`, …). When a part has two different numbers, it uses the one that matches the
  distributor number (for example `mouser#`) and lists the part, so you can correct the schematic.
- **Only the fields KiCost needs:** other fields are dropped, so KiCost can't stop on fields such as
  "Automotive Qualification" that differ between otherwise identical parts.
- **Missing part numbers:** parts without a part number are listed. Typically these are generic
  `Device:R` / `Device:C` parts with only a value, and they can't be priced.

> [!NOTE]
> Install KiCost once with `pip install kicost`, then run `kicost --setup` and add the API key of at
> least one distributor (Mouser and Digi-Key keys are free) in `~/.config/kicost/config.yaml`. The
> project itself is never changed.

## 📦 What's inside

| Folder | Contents | Path variable |
|---|---|---|
| [`symbols/`](symbols) | 16 symbol libraries `GO_<category>`, 326 symbols | `GOCONTROLL_SYMBOL_DIR` |
| [`footprints/`](footprints) | Footprint library `GOcontroll.pretty`, 330 footprints | `GOCONTROLL_FOOTPRINT_DIR` |
| [`3dmodels/`](3dmodels) | STEP / WRL models used by the footprints | `GOCONTROLL_3DMODEL_DIR` |
| [`design_blocks/`](design_blocks) | Design block library `GOcontroll.kicad_blocks` | `GOCONTROLL_DESIGN_BLOCK_DIR` |
| [`template/`](template) | Drawing sheet `GOcontroll.kicad_wks` | `GOCONTROLL_TEMPLATE_DIR` |
| [`datasheets/`](datasheets) | Notes on selected parts | – |
| [`tools/`](tools) | Setup, project update and KiCost BOM scripts | – |

## 🔣 Symbol libraries

<table>
<tr>
<td align="center"><img src="docs/images/symbol_TCAN4550.svg" height="260" alt="TCAN4550 symbol"><br><sub><code>GO_Interface:TCAN4550RGYRQ1</code></sub></td>
<td align="center"><img src="docs/images/symbol_LP5012.svg" height="260" alt="LP5012 symbol"><br><sub><code>GO_Drivers:LP5012RUKR</code></sub></td>
<td align="center"><img src="docs/images/symbol_INA302.svg" height="200" alt="INA302 symbol"><br><sub><code>GO_Sensors:INA302A2QPWRQ1</code></sub></td>
<td align="center"><img src="docs/images/symbol_LM74700.svg" height="140" alt="LM74700 symbol"><br><sub><code>GO_Power:LM74700QDBVRQ1</code></sub></td>
</tr>
</table>

| Library | Symbols | Contents |
|---|---:|---|
| `GO_Audio` | 3 | Audio amplifiers, speaker |
| `GO_Capacitors` | 48 | Capacitors, supercapacitors |
| `GO_Connectors` | 55 | Connectors, SIM holder, Tag-Connect, EMC spring contact |
| `GO_Crystals` | 3 | Crystals and oscillators |
| `GO_Diodes` | 9 | TVS and ESD protection diodes |
| `GO_Drivers` | 5 | LED drivers, motor driver, gate driver |
| `GO_Inductors` | 10 | Inductors and ferrite beads |
| `GO_Interface` | 19 | CAN, USB hubs, Ethernet PHY, display bridges, level translators, isolators |
| `GO_MCU` | 7 | Microcontrollers (S32K, SPC58) |
| `GO_Misc` | 3 | Test point, tactile switch, RGB LED |
| `GO_Modules` | 7 | OSM, ESP32, LTE and Bluetooth modules, Raspberry Pi Zero |
| `GO_Power` | 35 | Regulators, buck / buck-boost converters, ideal diodes, eFuses, load switches, chargers, references, AC/DC module |
| `GO_Resistors` | 69 | Resistors and resistor networks |
| `GO_Sensors` | 7 | IMU, temperature sensor, current monitors, ADCs |
| `GO_Transformers` | 44 | Transformers |
| `GO_Transistors` | 2 | MOSFETs |

All footprints live in the single `GOcontroll` footprint library.

## 🧩 Design blocks

Reusable sub-circuits from the Moduline M2 / L5. Place them with **Place → Design Block**. Each one
is placed as a hierarchical sheet, so give every instance its own reference range.

| Block | Circuit | Ports |
|---|---|---|
| `pol_buck_5v0` | TPS62903-Q1 POL buck, 5.0 V | VIN, EN, VOUT, PG |
| `pol_buck_3v3` | TPS62903-Q1 POL buck, 3.3 V | VIN, EN, VOUT, PG |
| `usb_vbus_switch` | TPS2041B-Q1 USB VBUS switch | IN, EN#, OUT, OC# |
| `can_transceiver` | TCAN1044AV-Q1 CAN-FD transceiver | TXD, RXD, STB, CAN_H, CAN_L |
| `module_slot` | GOcontroll module slot HSEC8-150 | IO1..IO13, INT, RESET, CS, 3V3, 5V |

## 📐 Drawing sheet

In **File → Page Settings…** (schematic and PCB) choose
`${GOCONTROLL_TEMPLATE_DIR}/GOcontroll.kicad_wks`. Besides the title block fields it uses the text
variables `${PRODUCT}`, `${PRODUCT_DESC}`, `${ARTICLE_NO}`, `${DOC_NO}` and `${PCB_SPEC}`. Set them
per project in **File → Schematic Setup → Text Variables**.

## 📏 Conventions

| Item | Convention |
|---|---|
| Symbol fields | `Description`, `Manufacturer`, `Manufacturer Part Number`, `Datasheet` (URL) on every part. Generic series symbols leave the part number empty: set it per placed part. KiCost reads these fields directly. |
| Symbol names | The manufacturer part number, with only `A–Z a–z 0–9 _ - . + ,` (`#PBF` becomes `_PBF`; the `Manufacturer Part Number` field keeps the exact number). |
| Passives | `R_0402_10k`, `C_0402_100n_16V_X7R`, `CP_Elec_6.3x6.1_100u_6.3V`, `L_2520_0.15u_7.3A`. The `Value` field shows the readable value (`10kΩ`, `0.1µF`). |
| Pins | On the 100 mil (2.54 mm) grid. Pins that share a net use a KiCad 10 native pin stack (`[1,3,5]`). |
| Footprints | Courtyard on `F.CrtYd` (0.05 mm line), type set to SMD or through-hole, description with the part and its datasheet. |
| Footprint names | IPC-7351 names where they exist; `-L` / `-M` suffixes for the least / most density level. |
| 3D models | `${GOCONTROLL_3DMODEL_DIR}/<file>.step`, never an absolute path. |

## ➕ Adding parts

1. Put the symbol in the `GO_<category>` library that fits. Only add a new
   `GO_<category>.kicad_sym` when none does.
2. Fill in `Description`, `Manufacturer`, `Manufacturer Part Number` and `Datasheet`, and link the footprint as
   `GOcontroll:<name>`.
3. Put the footprint in `GOcontroll.pretty` and its 3D model in `3dmodels/`.
4. Run the setup script again when you added a library file, so KiCad picks it up.

---

<div align="center">
<sub>Made by <b>GOcontroll</b> for the Moduline hardware family · built with <a href="https://www.kicad.org">KiCad</a></sub>
</div>

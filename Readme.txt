Configuration in Kicad:

Preferences --> Configure Paths…
	Add following Environment Variable Name
		GOCONTROLL_3DMODEL_DIR
		GOCONTROLL_FOOTPRINT_DIR
		GOCONTROLL_SYMBOL_DIR
		GOCONTROLL_TEMPLATE_DIR

Preferences --> Manage Symbol Libraries… --> Add Existing Library To Table

Preferences --> Manage Footprint Libraries… --> Add Existing Library To Table

Preferences --> Manage Design Block Libraries… --> Add Existing Library To Table
	design_blocks/GOcontroll.kicad_blocks

Design blocks (Place --> Design Block, KiCad 9 or later): reusable sub-circuits of the Moduline M2 / L5,
placed as a hierarchical sheet; give each instance its own reference range.
	pol_buck_5v0       TPS62903-Q1 POL buck, 5.0 V (ports VIN, EN, VOUT, PG)
	pol_buck_3v3       TPS62903-Q1 POL buck, 3.3 V (ports VIN, EN, VOUT, PG)
	usb_vbus_switch    TPS2041B-Q1 USB VBUS switch (ports IN, EN#, OUT, OC#)
	can_transceiver    TCAN1044AV-Q1 CAN-FD transceiver (ports TXD, RXD, STB, CAN_H, CAN_L)
	module_slot        GOcontroll module slot HSEC8-150 (ports IO1..IO13, INT, RESET, CS, 3V3, 5V)

Drawing sheet: template/GOcontroll.kicad_wks (via GOCONTROLL_TEMPLATE_DIR).

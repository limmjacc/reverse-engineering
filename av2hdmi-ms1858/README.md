# GANA AV2HDMI converter (MacroSilicon MS1858S)

A cheap composite video (RCA) to HDMI converter box. The goal is to identify the chips, read the I2C EEPROM, and learn how the MS1858 scaler boots and is configured.

## Device

- Case marking: `GANA MINI AV2HDMI UP Scaler 1080P`. INPUT is on one side (3 RCA jacks: video, audio L, audio R) and OUTPUT on the other (HDMI type A).
- Board silkscreen: `MS1858 AV to HDMI v1.0  00170C`, `20190320 GCX` (probably a layout date of 2019-03-20).
- Powered over USB (5 V), regulated down to 3.3 V on the board.
- The case top was held on with adhesive (the white residue in the case photo).

## Photos

| File | What it shows |
|---|---|
| [IMG_1265-case-top.jpg](photos/IMG_1265-case-top.jpg) | Case top with branding |
| [IMG_1266-ms1858s-scaler.jpg](photos/IMG_1266-ms1858s-scaler.jpg) | The main chip, MacroSilicon MS1858S |
| [IMG_1267-board-bottom-sdram.jpg](photos/IMG_1267-board-bottom-sdram.jpg) | Bottom side: Winbond SDRAM (U14), RCA jacks, 1080P/720P pads |
| [IMG_1268-eeprom-regulator.jpg](photos/IMG_1268-eeprom-regulator.jpg) | T24C08A EEPROM (U13) and AMS1117-3.3 regulator (U15) |
| [IMG_1269-es7241-audio-adc.jpg](photos/IMG_1269-es7241-audio-adc.jpg) | ES7241 audio ADC (U6) |

## Identified components

All markings were read from the photos. Part functions come from public datasheets and listings. See [docs/background-research.md](docs/background-research.md) for sources and confidence levels, and [docs/how-it-works.md](docs/how-it-works.md) for the signal path and functional gaps.

| Ref | Marking | Part | Role on this board |
|---|---|---|---|
| (top, centre) | `MACRO SILICON MS1858S PBA-MNALG0Z 1841` | MacroSilicon MS1858S, fine-pitch QFP | Composite video decoder, deinterlacer, scaler and HDMI transmitter in one chip, with an embedded 8051 MCU. Date code 1841 is likely 2018 week 41. |
| U14 | `Winbond 3212H W981616BH-6` | Winbond 16 Mbit SDR SDRAM (512K x 2 banks x 16), 50-pin TSOP II, 3.3 V, -6 speed grade | Frame buffer for deinterlacing and scaling (inferred) |
| U13 | `T24C08A 18yF1` | 24C08-class I2C EEPROM, 8 Kbit (1 KB), SOIC-8 | Likely holds the 8051 code overlay and settings loaded at boot. MacroSilicon's MS1858E reference design uses an AT24C08 in the same role (not yet confirmed on this board) |
| U6 | `ES 7241 BIN484` | Everest Semiconductor ES7241-family stereo audio ADC | Digitises the L/R RCA audio for the scaler to embed in HDMI (inferred) |
| U15 | `AMS1117 3.3 Q806` | AMS1117-3.3 LDO regulator, SOT-223 | 5 V USB to 3.3 V rail |

Other features:

- **1080P / 720P pads:** five plated pads on the board edge, labelled `1080P` and `720P`. These are probably the footprint for a slide switch that selects the output resolution. On the MS1858E, GPIO1 selects 720p60 or 1080p60 (not yet traced on this board).
- **Passives:** many 0603/0805 capacitors and resistors; resistor markings `220` (22 ohm, likely series termination), `103` (10 k), `102` (1 k) and `152` (1.5 k) are visible.
- **Unpopulated:** the D1 to D5 footprints near the scaler appear empty in the photo.

## Where the code lives and how to read it

The box has two places that hold code. The SDRAM only holds picture data and is wiped at power-off.

### 1. The EEPROM (U13): easy, start here

- **Contents (expected):** a small 8051 code overlay plus settings, behind a header and checksums. On the MS1858E the overlay is 0x310 bytes after a 0x40-byte header, which fits in this 1 KB part.
- **Reading it:** it is a plain I2C 24C08 at 0x50 to 0x53. Use [beaglebone/dump_eeprom.py](beaglebone/dump_eeprom.py), which is read-only. It reads every block twice, compares them, and saves a 1 KB image with its SHA-256.
- **Voltage:** use the BeagleBone (3.3 V). The Nano drives 5 V, and many CH341A boards put 5 V on the data lines. The EEPROM tolerates that, but the MS1858S on the same lines may not.
- **In circuit vs. desoldered:** in circuit, the 3.3 V fed to U13 also reaches the MS1858S through the shared rail (the MS1858E project warns about back-powering). If the read is unreliable, lift U13 and read it on its own.
- **Checking it:** [scripts/check_eeprom.py](scripts/check_eeprom.py) looks for the MS1858E magic `MSES8858SE`, checks both checksums and can extract the overlay code for Ghidra (8051, base 0x0040). If the magic is missing, this chip uses a different layout, which is itself a finding.
- Keep the original image and its hash in `dumps/` before trying anything else.

### 2. The mask ROM inside the MS1858S: the main firmware, harder

- **Contents:** most of the logic (video setup, HDMI, main loop), fixed at the factory.
- **No direct read:** there is no debug port and no documented read command. Slave mode (MCUSEL grounded) gives I2C access to registers, probably not to the ROM.
- **The route in is the EEPROM.** Write a custom overlay that the 8051 runs at boot. It reads code memory with `MOVC A,@A+DPTR` and sends the bytes out: into the EEPROM in chunks, or bit-banged on a spare GPIO into the BeagleBone. The overlay must pass the checksum check, which `check_eeprom.py` already computes. The related MacroSilicon USB capture chips have been disassembled from mask ROM this way (see the research doc).
- This writes to the EEPROM, so only try it after the original is safely dumped.

### Order of work

1. Dump U13 and save the original.
2. Run `check_eeprom.py` to confirm (or rule out) the MS1858E layout.
3. Capture the boot I2C traffic between the scaler and U13.
4. Only then try a custom overlay to dump the mask ROM.

## Status

- Photos converted and parts identified from markings.
- Nothing has been powered, probed or read yet.

## Next steps

1. Find the EEPROM's SDA, SCL, VCC and GND pins (24C08 pinout: 5 = SDA, 6 = SCL, 8 = VCC, 4 = GND) and confirm with a continuity check to the MS1858S.
2. Read U13 out of circuit or in circuit (with the board unpowered and the CH341A or an Arduino at 3.3 V). It is only 1 KB, so a full dump is quick. Keep the original image before any writes.
3. Compare the dump with the published MS1858E EEPROM header notes (see the research doc).
4. Power it up and capture I2C traffic between the scaler and EEPROM at boot with a logic analyser or the BeagleBone.
5. Check the HDMI DDC lines (EDID reads) and whether the 1080P/720P pads change what the scaler reports.

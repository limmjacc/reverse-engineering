# Background research

Research notes on the parts of the GANA AV2HDMI board. Confidence is stated for each claim. Nothing here has been measured on the board yet.

## What the device does

A composite video (CVBS, the yellow RCA) signal is analog, interlaced, standard definition (480i NTSC or 576i PAL). An AV-to-HDMI box has to:

1. Decode the analog CVBS signal into digital video (sync separation, colour decoding).
2. Deinterlace the two fields into full frames. This needs a frame buffer, which is why there is an external SDRAM.
3. Scale up to 720p or 1080p.
4. Digitise the stereo analog audio (the ES7241 ADC) and embed it in the HDMI stream.
5. Drive the HDMI TMDS output and handle the DDC/EDID handshake with the TV.

On this board the MS1858S does steps 1, 2, 3 and 5 on one chip. The "1080P" claim on the case is marketing. The source is about 720 x 480, so the output can never carry more detail than that.

## MacroSilicon MS1858S

- MacroSilicon (Shenzhen) makes low-cost video bridge chips. They are best known for the MS2109 and MS2130 USB HDMI capture chips.
- A MacroSilicon-branded portfolio page lists the MS1858 as a CVBS to HDMI converter with HDMI 1.4 output, 720p60 maximum, QFN-48 and 3.3 V. **This conflicts with the board:** the chip here is a large QFP and the box claims 1080p. The `S` suffix is probably a different package or variant. Treat the portfolio figures as unconfirmed for this chip.
- A Chinese-language datasheet for the related **MS1858E** ("CVBS and S-Video to HD converter") shows a block diagram with an analog video decoder, a deinterlacer, a TMDS core and an **embedded MCU**. It is marked confidential, so it is referenced here but not copied into this repo.
- Community reverse engineering of the MS1858E says the embedded MCU is an **8051** that runs from internal mask ROM and loads a code and settings overlay from an external **I2C EEPROM** at boot. The same pattern is documented for MacroSilicon's MS21xx USB capture chips, which load firmware from a 24C16 EEPROM.

Confidence: high that this is a CVBS to HDMI scaler; medium that the 8051 plus EEPROM overlay scheme applies to the MS1858S exactly as it does to the MS1858E.

## Winbond W981616BH-6 (U14)

- 16 Mbit SDR SDRAM, organised 512K words x 2 banks x 16 bits, in a 50-pin TSOP II package, 3.3 V. The -6 grade is the 166 MHz speed bin.
- Source: Winbond datasheet mirror, revision A2 (February 2000). The part is old and now obsolete. Its successor is the W9816G6.
- 2 MB is enough for a few standard-definition frames (720 x 576 x 2 bytes for YUV 4:2:2 is about 0.8 MB), which fits its role as the deinterlace frame buffer.

Confidence: high on the part, medium on the role (inferred from the architecture).

## T24C08A (U13)

- 24C08-class I2C serial EEPROM: 8 Kbit (1,024 bytes) in four 256-byte blocks, SOIC-8. The `T` prefix is a Chinese second-source maker's mark. The pinout follows the standard 24Cxx layout (1 to 3 = A0 to A2 or NC, 4 = GND, 5 = SDA, 6 = SCL, 7 = WP, 8 = VCC).
- A 24C08 occupies I2C addresses 0x50 to 0x53 (one per 256-byte block).
- An open-source programmer tool (rvlprog) reports reading a T24C08A in circuit on an HDMI capture stick, with output bit-identical to the vendor tool.

Confidence: high on the part. The contents are unknown until it is dumped.

## Everest Semiconductor ES7241 (U6)

- Everest makes low-cost audio codecs and ADCs. The ES7241 family is a stereo delta-sigma audio ADC (around 100 dB SNR) with I2S or left-justified output. The Linux kernel has a device-tree binding for `everest,es7241`.
- The public datasheets found are for the ES7241D in QFN-16 (3 x 3 mm). The chip on this board is a small leaded package marked `ES 7241 BIN484`, so the exact variant is unconfirmed.
- Its role here is almost certainly digitising the white and red RCA audio inputs into I2S for the MS1858S to embed in HDMI.

Confidence: high on the function, low on the exact variant and pinout.

## AMS1117-3.3 (U15)

- Common 1 A LDO regulator in SOT-223, fixed 3.3 V output. It drops USB 5 V to the 3.3 V rail used by the scaler, SDRAM, EEPROM and ADC.

Confidence: high.

See [how-it-works.md](how-it-works.md) for the signal path, each part's job and the box's functional gaps.

## Prior work worth reading

- astauffenberg/MS1858: an MS1858E research archive (8051 firmware, EEPROM overlay, register map). The repo returned 404 on 2026-12-06, so it may have been removed or made private.
- [domin746826/MS1858E-Reverse-Engineering, issue 2](https://github.com/domin746826/MS1858E-Reverse-Engineering/issues/2): EEPROM header contents and an EEPROM image editor. Not all fields are verified on hardware.
- [kraln/macrosilicon_firmware](https://github.com/kraln/macrosilicon_firmware): custom EEPROM firmware for MacroSilicon USB video chips, rebuilt from mask ROM disassembly. It covers a related family, not the MS1858.
- [BertoldVdb/ms-tools](https://github.com/BertoldVdb/ms-tools) and [sandbox-pokhara/ms21xx-firmware-research](https://github.com/sandbox-pokhara/ms21xx-firmware-research): tools and notes for MS2106, MS2109 and MS2130.

## Sources

- [MacroSilicon product portfolio](https://macrosilicon-cf-pages.pages.dev/products)
- [MS1858E datasheet (Chinese, LCSC mirror)](https://atta.szlcsc.com/upload/public/pdf/source/20250210/49EF8F697730E94ADF4D7F6216C336C5.pdf)
- [Winbond W981616BH datasheet mirror](https://dtsheet.com/model/3825701)
- [ES7241D at LCSC](https://www.lcsc.com/product-detail/C389154.html)
- [Linux binding for everest,es7241](https://www.kernel.org/doc/Documentation/devicetree/bindings/sound/everest%2Ces7241.txt)
- [rvlprog merge request: ee_24..08 tested on a T24C08A](https://gitlab.com/spectrum70/rvlprog/-/merge_requests/1)
- [Linux kernel eeprom driver (24Cxx addressing)](https://docs.kernel.org/6.6/misc-devices/eeprom.html)

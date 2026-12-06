# How the AV2HDMI box works

How a composite signal becomes HDMI on this board, what each part does, and where the design falls short. The closest public documentation is for the sister chip, the **MS1858E**. Facts taken from it are marked "(MS1858E)" and need confirming on the MS1858S in this box.

## Signal path

```
 yellow RCA (CVBS) ──► MS1858S video ADC ─► 3D comb decoder ─► deinterlacer ─► scaler ─► HDMI TX ─► HDMI out
                                                     ▲   frame buffer   ▲                 ▲
                                                     └── W981616BH SDRAM┘                 │
 white/red RCA ─► ES7241 audio ADC ── I2S ────────────────────────────────────────────────┘
                     8051 MCU in MS1858S ◄─ I2C ─► T24C08A EEPROM (settings and code overlay)
 USB 5 V ─► AMS1117 ─► 3.3 V  (plus a 1.2 V core rail, regulator not yet found)
```

## Stage by stage

1. **Sampling.** Composite video is one analog wire that carries brightness, colour and sync together. The chip samples it with a 9-bit ADC at 54 MHz, behind a built-in low-pass filter and automatic gain control. It accepts 0.45 to 1.1 V peak to peak (MS1858E).
2. **Decoding.** The chip finds the sync pulses, works out the standard (NTSC or PAL, values 0 to 6 in an internal register), and separates brightness from colour. The MS1858E uses a "3D" comb filter, which compares neighbouring frames as well as neighbouring lines. That reduces the rainbow and crawling-dot artifacts of composite video, but needs frame memory.
3. **Deinterlacing.** Standard definition arrives as 480i: two half-frames (fields) of alternating lines, 60 per second. A modern TV wants whole frames. The chip uses "3D", meaning motion-adaptive, deinterlacing (MS1858E). It keeps previous fields in memory, weaves still areas together at full detail, and fills in moving areas. **This is why the SDRAM is there.** 2 MB holds a few standard-definition frames.
4. **Scaling.** It scales horizontally and vertically to 720p60 or 1080p60, and can convert frame rates (MS1858E). It also has brightness, contrast, hue, colour-temperature adjustment, an on-screen display and a built-in test pattern.
5. **Audio.** The ES7241 turns the left and right RCA audio into digital I2S, and the scaler embeds it in the HDMI stream. The MS1858E has this audio ADC built in. Its presence here suggests the MS1858S does not, which fits the S being the older, less integrated chip.
6. **HDMI output.** The chip sends 24-bit RGB or YUV over TMDS and supports hot-plug detect, the DDC lines and A/V mute (MS1858E).
7. **Control.** An 8051 inside the chip runs firmware from mask ROM. At boot it reads the EEPROM at I2C address 0x50. A valid header (magic string `MSES8858SE` on the MS1858E) and checksums make it load a small code overlay and settings, such as GPIO functions and signal thresholds. A bad checksum makes it ignore the overlay. Grounding the MCUSEL pin instead turns the chip into an I2C slave for an external controller (MS1858E).

## What each part does

| Part | Job | What if it fails |
|---|---|---|
| MS1858S | Everything video, plus the control MCU | Nothing works |
| W981616BH SDRAM | Field and frame memory for the comb filter and deinterlacer | Corrupt or frozen picture, or no picture |
| T24C08A EEPROM | Overlay code and settings for the 8051 | The chip falls back to mask ROM defaults (if the checksum fails) |
| ES7241 | Stereo audio ADC | Picture fine, no sound |
| AMS1117-3.3 | 3.3 V rail from USB | Dead box, or a hot regulator |
| 27 MHz crystal (expected, not yet located) | Master clock | No output |
| 1080P / 720P pads | Probably a switch on a GPIO. On the MS1858E, GPIO1 selects 720p60 or 1080p60. | Stuck at one resolution |

## Gaps in its functionality

These are inferred from how the chip works and from community reports. Each can be tested on the bench.

- **"1080P" adds no detail.** The source is about 720 x 480 at best. Upscaling makes it big, not sharp, and 720p often looks the same or better.
- **Lag.** Motion-adaptive deinterlacing must hold at least a field or two, so expect very roughly 30 to 60 ms of delay. That is fine for video, but noticeable for retro gaming.
- **240p retro consoles.** Older consoles send a non-standard "240p" signal. Scalers like this often treat it as 480i, which causes flicker, combing or a lost lock. Dedicated retro scalers (the OSSC and RetroTINK) exist because of this.
- **No aspect-ratio control.** 4:3 is most likely stretched to fill 16:9. Check on a TV.
- **No S-Video jack.** The chip family supports S-Video (MS1858E), but this box only has composite, so the better input goes unused.
- **Weak or noisy signals.** The stock firmware shows a blue screen when it loses lock, and can drop sync on weak signals. The community has patches that show snow instead.
- **Standards.** NTSC and PAL are handled. SECAM and odd modes such as PAL-60 are unconfirmed.
- **Audio is stereo PCM only**, and it is tied to the picture. There is no separate audio output.
- **Fixed output.** It does not adapt to the TV's capabilities and simply outputs the selected mode.
- **Power and grounding.** It is powered from USB with a shared ground, so ground loops can cause hum or rolling bars.

## Bench tests that would confirm these

1. Find the 27 MHz crystal and the 1.2 V regulator on the top side.
2. Trace the 1080P/720P pads to a scaler pin, and the EEPROM's SDA and SCL lines.
3. Dump the EEPROM and look for the `MSES8858SE` header and the checksum layout. The board's 1 KB 24C08 is big enough for the MS1858E's stock overlay, which is 0x310 bytes after a 0x40-byte header.
4. Capture the boot I2C traffic, which shows exactly what the 8051 reads.
5. Feed it a 240p source and a 480i source, measure lag with a camera, and check the aspect ratio.

## Sources

- MS1858E datasheet, revision B/0 (Chinese, marked confidential by MacroSilicon; summarised here, not reproduced): [LCSC mirror](https://atta.szlcsc.com/upload/public/pdf/source/20250210/49EF8F697730E94ADF4D7F6216C336C5.pdf)
- [domin746826/MS1858E-Reverse-Engineering](https://github.com/domin746826/MS1858E-Reverse-Engineering): EEPROM header, checksums, overlay hooks, registers, no-signal patches

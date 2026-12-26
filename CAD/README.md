# Aeris enclosure

210 x 134 x 110 mm (the dust hood adds 8 mm at the back). `source/aeris.py` is the parametric source (CadQuery): edit the values at the top and run `python aeris.py out`.
Fusion 360: upload `Aeris_assembled.step`. `REF_` bodies are stand-ins for electronics, do not print them.

## Print list: 7 pieces
| Part | Material / note |
|---|---|
| body | PETG, floor down, 0.2 mm, 3 walls. Includes PCB, buck and MQ mounts and the dust hood |
| lid | top face down |
| side_panel | outer face down |
| display_bezel | black, front face down |
| display_jaw_left / right | lying on side |
| sharp_carrier | back plate down |

Stick four self-adhesive rubber feet underneath (not printed).

## Assembly
1. Slide the DHT22 into the left-front rails and each MQ board into its posts, sensor can facing right.
2. Snap in the zero PCB (150 x 90) and the LM2596S (43 x 21).
3. Sharp sensor in its carrier: printed face inward, connector DOWN. Add a foam ring and slide the carrier into the rear rails. Glue coarse mesh inside the hood.
4. Snap in the bezel, lower the TFT behind it, slide a jaw down each side.
5. Fit the DC jack, wire, snap on the side panel and lid. Take the lid off to reach USB.

## Check before printing
- Measure PCB, LM2596S, TFT and MQ boards. A broken or wrong built-in snap means reprinting the body, so test-print a small section first.
- Keep 3 mm clear along the PCB long edges, and solder joints under 6 mm.
- Tune LID_BUMP, PANEL_BUMP and PIN_D if snaps are tight or loose.

## Electronics cautions
- MQ and Sharp outputs need voltage dividers for the ESP32.
- The Sharp LED needs its 150 ohm resistor and 220 uF capacitor.
- MQ-9 at constant 5 V is an uncalibrated gas trend. This is not a safety alarm.

![Assembled](images/view_assembled.png)

![Inside](images/view_internal_layout.png)

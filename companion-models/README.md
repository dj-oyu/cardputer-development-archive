# Pet Companion models

The Cardputer firmware uses the small compiled models in this directory. The
firmware pins a revision of this repository and the SHA-256 of each input.

- `companion_owl.aytrack` and `companion_robot.aytrack` are baked from
  `models/owl.blend` and `models/robot.blend`. The Blender files include
  labelled parts, shape keys and preview cameras.
- `companion_cloud.aytrack` and `companion_human.aytrack` use Cloud's idle
  and Human's seated turn, with the original joy and concern expressions.
  The original `cloud.hcz`, `human.hcz` and `fox.hcz` remain available to the
  external LCD player. These three files came from firmware commit `45cf72cf`.
- `companion_fox.aytrack` uses the shared-vertex track exported from
  `../fox-assets/practical-2k-bilateral-20261119/fox-2k-bilateral.blend`
  (source SHA-256 `7001d416993a33a057f47d40ad8d6773ffd6378c73b8bc528a7664d07e38b4b5`).
- `cardputer_adv.aynm` and `stackchan.aynm` are derived from M5Stack CAD.
  The copyright notice and MIT terms are in `LICENSE-M5Stack`.

To rebake the two Blender files, run from this directory:

```sh
blender -b --disable-autoexec --python-exit-code 1 --python generate_character_tracks.py -- --from-models
```

To rebake Cloud and Human, use Python with NumPy:

```sh
python import_character_tracks.py .
```

`SHA256SUMS` covers the firmware inputs.

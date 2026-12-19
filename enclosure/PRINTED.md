# Parts already printed

Parts printed from an earlier version of the model, to check at assembly. The STL files in `stl/` are always the latest version.

| Part | Printed from | What differs from the latest version |
|---|---|---|
| `4_case_back` | before commit 63527f8 (kickstand hinge fix), downloaded 16:31 UTC; kept | 225 mm wide (latest: 229). Hinge axis 0.8 mm from the plate's inner face: an M3 screw head cannot seat and no screwdriver reaches it. No speaker ring. |
| `7_kickstand` | before commit 63527f8; kept | pivot at z = 41.2 (latest: 38.8): goes with the old back only. |

## Using them anyway

- **Body and façade**: print them from `stl/case_225/` (225 mm wide, made with `CASE_225=1 python3 export.py`): 18 mm connector block, remotes flush with the sides. The fit check passes with that variant (`CASE_225=1 python3 fit_check.py`), and the old back sits on that body without overlap. No margin is left for the connectors' solder tails: thin wires, bent flat at the pins.
- **Hinge**: replace the two M3 × 14 screws by headless Ø3 × 16 mm pins (steel rod, or M3 screws with the head cut off), with a ~1 mm deep groove filed in the plate beside each outer lug to slide them in. Old kickstand with the old back.
- **Speaker**: glue it against the vents, without the ring.

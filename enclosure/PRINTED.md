# Parts already printed

Parts printed from an earlier version of the model, to check at assembly. The STL files in `stl/` are always the latest version.

| Part | Printed from | What differs from the latest version |
|---|---|---|
| `4_case_back` | before commit 63527f8 (kickstand hinge fix) | 225 mm wide (latest: 229). Hinge axis 0.8 mm from the plate's inner face: an M3 screw head cannot seat and no screwdriver reaches it. No speaker ring. |
| `7_kickstand` | before commit 63527f8 | pivot at z = 41.2 (latest: 38.8): goes with the old back only. |

## Using them anyway

- **Body**: the latest body is 229 mm wide and does not fit the old back. To keep the old back, print the body with `CENTRE = 18.0` and no recess at the remotes' ends (`W = CENTRE + 2 * (CLR + REM_L)`, 225 mm): the fit check passes, with no margin left for the connectors' solder tails (thin wires bent flat at the pins).
- **Hinge**: replace the two M3 × 14 screws by headless Ø3 × 16 mm pins (steel rod, or M3 screws with the head cut off), with a ~1 mm deep groove filed in the plate beside each outer lug to slide them in. Old kickstand with the old back.
- **Speaker**: glue it against the vents, without the ring.

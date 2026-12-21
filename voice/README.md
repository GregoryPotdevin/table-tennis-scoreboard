# Spoken score (optional)

A DFPlayer Mini says the score after each point. Without it, nothing changes: the scoreboard looks for the module for 10 s after it starts and stays silent if the module does not answer. To turn the voice off, hold the undo button 2 s: beeps + voice → beeps only → silent (the choice is saved).

## Parts

- DFPlayer Mini (or its MP3-TF-16P clone)
- a small 4–8 Ω speaker, 3 W at most, Ø 28–40 mm
- a microSD card, any size, formatted FAT32
- a 1 kΩ resistor

## Wiring

| DFPlayer | To |
|---|---|
| VCC | 5 V rail |
| GND | GND rail (either GND pin) |
| RX | 1 kΩ → C3 Mini GPIO 21 (TX) |
| TX | C3 Mini GPIO 20 (RX) |
| SPK1, SPK2 | the speaker |

The back has a ring over its vents, above the screen: glue a Ø40 speaker into it, cone towards the vents (a smaller one in the middle of the ring). The sound comes out behind the case and bounces off the wall: stick 3 mm pads on the back, or the wall covers the speaker. Tape the module in the free column beside the screen, opposite the power board. Hiss or clicks: add a 100 µF capacitor between VCC and GND at the module.

## The card

Copy the folders inside `sd/` (`01` and `10` to `30`, 493 files, 4.4 MB) to the root of the card. Copy only these files.

| File | Said |
|---|---|
| `10/001` … `30/021` | a whole score, said in one go: folder 10 + the server's points, file 1 + the receiver's (`17/006` = « sept, cinq », `11/002` = « un partout ») |
| `01/001` … `01/041` | the numbers 0 to 40, for scores past 20 |
| `01/101` / `102` | service à gauche / à droite |
| `01/103` / `104` | balle de set / balle de match |
| `01/105` / `106` | manche pour la gauche / la droite |
| `01/107` / `108` | victoire à gauche / à droite |
| `01/109` | changement de côté |
| `01/110` | annulé |
| `01/111` | nouveau match |

What is said and when: `firmware/scoreboard/include/voice.h`. The volume is `VOICE_VOLUME` (0–30) in the same file.

## Other voices

The clips were made with [Piper](https://github.com/rhasspy/piper) and its French "siwis" voice (trained on the SIWIS dataset, CC BY 4.0). `make_clips.py` remakes them, for example with other words. To use your own voice, record the same files (MP3) with the same numbers. Without the score folders 10–30 the scoreboard would wait for missing clips: keep the voice's or record them too.

# Spoken score (optional)

A DFPlayer Mini says the score after each point. Without it, nothing changes: the scoreboard looks for the module for 10 s after it starts and stays silent if the module does not answer. To turn the voice off without opening the case, take the microSD card out.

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

Stick the speaker inside the back, facing the vents above the board: the sound comes out behind the case and bounces off the wall. Hiss or clicks: add a 100 µF capacitor between VCC and GND at the module.

## The card

Copy the `sd/01` folder to the root of the card, so that the card holds `01/001.mp3` … `01/111.mp3`. Copy only these files: the module numbers files in the order they were written.

| File | Said |
|---|---|
| 001–041 | the numbers 0 to 40 |
| 101 / 102 | service à gauche / à droite |
| 103 / 104 | balle de manche / balle de match |
| 105 / 106 | manche pour la gauche / la droite |
| 107 / 108 | victoire à gauche / à droite |
| 109 | changement de côté |
| 110 | annulé |
| 111 | nouveau match |

What is said and when: `firmware/scoreboard/include/voice.h`. The volume is `VOICE_VOLUME` (0–30) in the same file.

## Other voices

The clips were made with [Piper](https://github.com/rhasspy/piper) and its French "siwis" voice (trained on the SIWIS dataset, CC BY 4.0). `make_clips.py` remakes them, for example with other words. To use your own voice, record the same files (MP3) with the same numbers.

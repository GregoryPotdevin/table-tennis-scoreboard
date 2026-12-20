#!/usr/bin/env python3
"""Builds the spoken-score clips for the DFPlayer's microSD card (folders 01 and 10-30).

The clips in sd/ were made with Piper (https://github.com/rhasspy/piper) and its French
"siwis" voice (trained on the SIWIS dataset, CC BY 4.0). To remake them, or to change the words:

    python3 make_clips.py PIPER_BINARY VOICE.onnx [SD_DIR]

ffmpeg must be installed. To use your own voice instead, record the same files (same numbers,
MP3) and put them on the card: the list is in README.md.
"""
import os
import subprocess
import sys
import tempfile

UNITS = ["zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix",
         "onze", "douze", "treize", "quatorze", "quinze", "seize", "dix-sept", "dix-huit", "dix-neuf"]
TENS = {20: "vingt", 30: "trente", 40: "quarante"}


def french(n):
    if n < 20:
        return UNITS[n]
    t, u = n - n % 10, n % 10
    if u == 0:
        return TENS[t]
    return TENS[t] + (" et un" if u == 1 else "-" + UNITS[u])


# (folder, file) -> words; must match firmware/scoreboard/include/voice.h
CLIPS = {(1, n + 1): french(n) + "." for n in range(41)}
# a whole score "a, b" in one clip (folder 10 + a, file b + 1), said in one go
# (a tie is "un partout")
CLIPS.update({(10 + a, b + 1): ("%s partout." % french(a)) if a == b else "%s, %s." % (french(a), french(b))
              for a in range(21) for b in range(21)})
PHRASES = {
    101: "Service à gauche.",
    102: "Service à droite.",
    103: "Balle de set !",
    104: "Balle de match !",
    105: "Manche pour la gauche !",
    106: "Manche pour la droite !",
    107: "Victoire à gauche !",
    108: "Victoire à droite !",
    109: "Changement de côté.",
    110: "Annulé.",
    111: "Nouveau match !",
}
CLIPS.update({(1, n): text for n, text in PHRASES.items()})

# trims the silence around each clip, so that "sept, cinq" does not drag
TRIM = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
        "silenceremove=start_periods=1:start_threshold=-40dB,areverse")


def main():
    only = os.environ.get("ONLY")  # e.g. ONLY=ties: remake the tie clips only
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    piper, model = sys.argv[1], sys.argv[2]
    sd = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "sd")
    with tempfile.TemporaryDirectory() as tmp:
        for (folder, num), text in sorted(CLIPS.items()):
            if only == "ties" and not (folder >= 10 and folder - 10 == num - 1):
                continue
            wav = os.path.join(tmp, "c.wav")
            subprocess.run([piper, "-m", model, "-f", wav, "--length_scale", "0.85", "-q"],
                           input=text.encode(), check=True, stderr=subprocess.DEVNULL)
            out = os.path.join(sd, "%02d" % folder)
            os.makedirs(out, exist_ok=True)
            mp3 = os.path.join(out, "%03d.mp3" % num)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", TRIM, "-ac", "1",
                            "-ar", "22050", "-b:a", "64k", "-map_metadata", "-1", "-id3v2_version", "0",
                            "-write_xing", "0", mp3], check=True)
            print("%02d/%03d.mp3  %s" % (folder, num, text))


if __name__ == "__main__":
    main()

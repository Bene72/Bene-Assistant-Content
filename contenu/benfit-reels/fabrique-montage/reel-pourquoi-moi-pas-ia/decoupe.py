"""Reel « Pourquoi moi et pas l'IA ? » (15 déc. 2026) — DÉCOUPAGE SEUL (demande de Bene : zéro effet, pas de sous-titres).
Source : video_1797354464889.mp4 (enregistrement d'écran ChatGPT + sa tête en bulle, 720x1600, 260 s, i/s variable).
Gardé : l'accroche, les moments « fous » (calme-toi, au chômage, my gosh, popopo, café, coach toxique, Terminator,
« hehehe »), tous les moments où il approche sa tête de l'écran (24,8 s, 92,8 s, la fin) et la fin entière.
"""
import subprocess, sys
SRC = sys.argv[1] if len(sys.argv) > 1 else "src.mp4"
OUT = sys.argv[2] if len(sys.argv) > 2 else "decoupe.mp4"
SEG = [
    (0.00, 11.76),    # accroche : pourquoi me choisir moi et non l'IA
    (23.77, 30.42),   # pourquoi vous allez me payer 100 € ? Putain vous n'êtes pas obligé (tête près de l'écran)
    (40.23, 44.30),   # « calme-toi ça, c'était moi quand même »
    (56.38, 65.28),   # « je suis au chômage » … « my goooosh »
    (85.58, 94.66),   # « popopopo » + « est-ce que t'es nul » (tête près de l'écran)
    (98.60, 103.03),  # « promis j'arrête le café avant 17 h, ça me rend fou »
    (118.39, 140.05), # coach très toxique, bouge ton cul, oui oui oui, mes adhérents s'en battent…
    (159.04, 169.44), # ne pas combattre l'IA, Terminator / Ghost in the Shell / Matrix, je meurs en 5 min
    (217.32, 222.49), # « alors pourquoi moi et pas vous ? hehehe »
    (241.22, 258.38), # la fin : 110 € calme-toi, je suis humain, je fais des erreurs (tête près de l'écran)
]
F = 0.008
import os
lst = []
for k, (a, b) in enumerate(SEG):
    p = f"seg{k:02d}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", SRC, "-t", f"{b - a:.3f}",
                    "-vf", "fps=30", "-af", f"afade=t=in:d={F},afade=t=out:st={b - a - F:.3f}:d={F}",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "320k", "-ar", "48000", p], check=True)
    lst.append(f"file '{os.path.abspath(p)}'")
open("liste.txt", "w").write("\n".join(lst) + "\n")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "liste.txt", "-c", "copy",
                "-movflags", "+faststart", OUT], check=True)
print("durée prévue", round(sum(b - a for a, b in SEG), 2))

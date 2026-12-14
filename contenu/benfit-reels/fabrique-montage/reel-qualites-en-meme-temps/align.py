"""Horodatage mot à mot de chaque plan : Parakeet sur le morceau, puis alignement sur le TEXTE EXACT du plan
(les sous-titres reprennent le texte du plan, jamais la sortie brute de la transcription).
  python align.py  → mots.json  (temps en secondes du fichier caméra)"""
import json, os, sys, wave, difflib, re, numpy as np, sherpa_onnx
import plan

M = os.environ.get("PARAKEET", "/home/claude/work/models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8")
WAV = os.environ.get("WAV", "/home/claude/work/a_070625_091.wav")


def norm(w):
    return re.sub(r"[^\wà-ÿ']", "", w.lower())


def main():
    rec = sherpa_onnx.OfflineRecognizer.from_transducer(
        encoder=f"{M}/encoder.int8.onnx", decoder=f"{M}/decoder.int8.onnx", joiner=f"{M}/joiner.int8.onnx",
        tokens=f"{M}/tokens.txt", model_type="nemo_transducer", num_threads=2)
    w = wave.open(WAV)
    a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    e = plan.energie(WAV)
    out = []
    for i, (s, t, ang, z, tr, txt, *_) in enumerate(plan.plans(WAV)):
        st = rec.create_stream()
        st.accept_waveform(16000, a[int(s * 16000):int(t * 16000)])
        rec.decode_stream(st)
        hw = []                                   # mots reconnus (texte, début)
        for tok, ts in zip(st.result.tokens, st.result.timestamps):
            if tok.startswith(" ") or not hw:
                hw.append([tok.strip(), s + ts])
            else:
                hw[-1][0] += tok
        mots = txt.split()
        sm = difflib.SequenceMatcher(None, [norm(m) for m in mots], [norm(h[0]) for h in hw])
        tt = [None] * len(mots)
        for blk in sm.get_matching_blocks():
            for k in range(blk.size):
                tt[blk.a + k] = hw[blk.b + k][1]
        # mots non reconnus : interpolation linéaire entre voisins connus
        known = [(k, v) for k, v in enumerate(tt) if v is not None]
        if not known:
            known = [(0, s + 0.05), (len(mots) - 1, t - 0.3)]
        for k in range(len(mots)):
            if tt[k] is None:
                lo = max([kv for kv in known if kv[0] < k], default=(-1, s), key=lambda kv: kv[0])
                hi = min([kv for kv in known if kv[0] > k], default=(len(mots), t - 0.15), key=lambda kv: kv[0])
                tt[k] = lo[1] + (hi[1] - lo[1]) * (k - lo[0]) / (hi[0] - lo[0])
        # Parakeet place souvent le début d'un mot un peu tôt : on recale sur l'attaque (énergie) à +0,25 s max
        for k in range(len(mots)):
            j0 = int(tt[k] * 200)
            seg = e[j0:j0 + 50]
            up = np.where(seg > -30)[0]
            if len(up):
                tt[k] = max(tt[k], (j0 + up[0]) / 200 - 0.02)
            tt[k] = min(max(tt[k], s), t - 0.05)
        for k in range(1, len(mots)):
            tt[k] = max(tt[k], tt[k - 1] + 0.06)
        out.append([[m, round(v, 3)] for m, v in zip(mots, tt)])
        print(i, " ".join(f"{m}@{v:.2f}" for m, v in zip(mots, tt)), flush=True)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mots.json"), "w"),
              ensure_ascii=False, indent=0)


if __name__ == "__main__":
    main()

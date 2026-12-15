"""Retranscrit chaque plan avec Whisper medium (fr) pour vérifier premier / dernier mot."""
import sys, wave, numpy as np, sherpa_onnx
M = "/home/claude/work/models/sherpa-onnx-whisper-medium"
rec = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=f"{M}/medium-encoder.int8.onnx", decoder=f"{M}/medium-decoder.int8.onnx",
                                                 tokens=f"{M}/medium-tokens.txt", language="fr", task="transcribe", num_threads=2)
def load(p):
    w = wave.open(p); return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
def tr(a, s, t, sr=16000):
    st = rec.create_stream(); st.accept_waveform(sr, a[int(s * sr):int(t * sr)]); rec.decode_stream(st); return st.result.text.strip()
if __name__ == "__main__":
    import plan
    a = load(sys.argv[1] if len(sys.argv) > 1 else "/home/claude/work/f/cam16.wav")
    only = set(int(x) for x in sys.argv[2:]) if len(sys.argv) > 2 else None
    for i, (s, t, *_) in enumerate(plan.plans("/home/claude/work/f/cam16.wav")):
        if only and i not in only: continue
        # whisper : morceaux ≤ 28 s
        print(i, f"{s:.2f}-{t:.2f}", tr(a, s, t), flush=True)

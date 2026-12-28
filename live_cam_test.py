#!/usr/bin/env python3
"""Live webcam test of the exported Sentinel face model (run on YOUR computer, not on Kaggle).

Setup (once):
    unzip sentinel_face_identity_model_bundle.zip && cd sentinel_face_identity_model
    pip install insightface onnxruntime opencv-python pqcrypto cryptography numpy pandas pyttsx3   # onnxruntime-gpu if you have an NVIDIA GPU
    python live_cam_test.py

Keys in the camera window:
    e  enrol the LARGEST face in front of the camera (asks the name in the terminal; 5 frames are averaged)
       -> enrol as many people as you like; each one is greeted when enrolled
    i  toggle identify mode (1:N over everyone enrolled, DEFAULT) / verify mode (claim = selected name)
    n  select next enrolled name (verify mode)
    r  REVOKE + re-issue the selected name (new salt, version+1) - shows the old template is now useless
    v  toggle the voice on/off
    q  quit

MULTI-FACE: every face in the frame gets its own box and label, and each recognised person is greeted
("Hello <name>"). The same name is not repeated more often than --cooldown seconds.

Stored templates are CANCELLABLE (salted key-seeded orthogonal projection) inside the post-quantum vault
(ML-KEM-768 + AES-256-GCM). Raw embeddings are never written to disk.
"""
import argparse, getpass, json, os, queue, shutil, sys, threading, time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sentinel_face_identity import FaceIdentityModel, CancellableTransform, PQVault, VaultError, EMB_DIM  # noqa: E402

GREEN, RED, AMBER = (0, 200, 0), (0, 0, 255), (0, 200, 255)


def embed_faces(model, frame, min_score=0.5, max_faces=6):
    """Detect ALL faces in a frame and embed each one.
    Returns a list of (bbox[x1,y1,x2,y2], embedding, det_score), largest face first.
    Uses the detector and recogniser already loaded inside the model (no changes to the model file)."""
    from insightface.utils import face_align
    emb = model.embedder
    bboxes, kpss = emb.app.det_model.detect(frame, max_num=0, metric="default")
    if bboxes is None or len(bboxes) == 0 or kpss is None:
        return []
    areas = (bboxes[:, 2] - bboxes[:, 0]) * (bboxes[:, 3] - bboxes[:, 1])
    order = np.argsort(-areas)[:max_faces]
    crops, keep = [], []
    for k in order:
        if float(bboxes[k, 4]) < min_score:
            continue
        crops.append(face_align.norm_crop(frame, kpss[k], 112))
        keep.append(int(k))
    if not crops:
        return []
    F = np.asarray(emb.rec.get_feat(crops), dtype=np.float32).reshape(len(crops), -1)
    F /= (np.linalg.norm(F, axis=1, keepdims=True) + 1e-12)
    return [(bboxes[k, :4].astype(int), F[i], float(bboxes[k, 4])) for i, k in enumerate(keep)]


class Speaker:
    """Offline text-to-speech (pyttsx3) running in its own thread so the camera never stutters."""

    def __init__(self, enabled=True, cooldown=5.0, template="Hello {name}"):
        self.enabled = enabled
        self.cooldown = cooldown
        self.template = template
        self.last = {}
        self.q = queue.Queue(maxsize=1)
        self.available = False
        if not enabled:
            return
        try:
            import pyttsx3  # noqa: F401
        except Exception:
            print("voice disabled: run  pip install pyttsx3  to hear names spoken")
            self.enabled = False
            return
        self.available = True
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self):
        import pyttsx3
        try:
            engine = pyttsx3.init()          # create the engine inside the thread that uses it
        except Exception as e:
            print("voice disabled:", e)
            self.available = False
            return
        while True:
            text = self.q.get()
            if text is None:
                break
            try:
                engine.say(text)
                engine.runAndWait()
            except Exception:
                pass

    def say_name(self, name):
        if not (self.enabled and self.available) or not name:
            return
        now = time.time()
        if now - self.last.get(name, 0.0) < self.cooldown:
            return
        if self.q.full():                     # already speaking something: skip, it will be retried next round
            return
        self.last[name] = now
        self.q.put(self.template.format(name=name))

    def say_now(self, text):
        """Speak right away (used for the enrolment greeting), skipping the cooldown."""
        if not (self.enabled and self.available):
            return
        try:
            while True:                       # drop anything still waiting in the queue
                self.q.get_nowait()
        except queue.Empty:
            pass
        self.q.put(text)

    def toggle(self):
        if self.available:
            self.enabled = not self.enabled
        return self.enabled


class CamStore:
    """Enrol / verify / identify / revoke on cancellable templates held in a PQVault (no camera or GUI here).

    Decrypted templates and their projection matrices are cached in memory so that several faces per frame
    do not repeat the decapsulation + matrix generation for every comparison. The cache is dropped on
    enrol/revoke and when the program ends."""

    def __init__(self, vault_dir, passphrase, master_key):
        self.vault = PQVault(vault_dir)
        if self.vault.keyfile.exists():
            self.vault.unlock(passphrase)
        else:
            self.vault.initialize(passphrase)
        self.T = CancellableTransform(master_key, dim=EMB_DIM)
        self._cache = {}

    @staticmethod
    def rid(name):
        return f"cam:{name}"

    def names(self):
        rows = self.vault.db.execute("SELECT identity FROM sealed WHERE kind='ctemplate' ORDER BY identity").fetchall()
        return [r[0] for r in rows]

    def enroll(self, name, emb, version=None, salt=None):
        old = self.names()
        if version is None:
            version = 0
            if name in old:
                version = self.T.unpack(self.vault.get(self.rid(name), "ctemplate"))[2] + 1
        salt = salt or self.T.new_salt()
        blob = self.T.pack(self.T.protect(emb, name, salt, version), salt, version)
        self.vault.add(self.rid(name), "ctemplate", name, "webcam", blob)
        self._cache.pop(name, None)
        return version

    def _entry(self, name):
        e = self._cache.get(name)
        if e is None:
            vec, salt, ver = self.T.unpack(self.vault.get(self.rid(name), "ctemplate"))
            e = (vec, self.T.matrix(name, salt, ver))
            self._cache[name] = e
        return e

    def score(self, name, probe_emb):
        vec, M = self._entry(name)
        return float(self.T.apply(M, probe_emb) @ vec)

    def verify(self, name, probe_emb, thr):
        s = self.score(name, probe_emb)
        return s >= thr, s

    def identify(self, probe_emb, thr):
        best, who = -2.0, None
        for n in self.names():
            s = self.score(n, probe_emb)
            if s > best:
                best, who = s, n
        return (who if best >= thr else None), who, best

    def revoke(self, name, emb):
        """New salt + version+1, re-enrol. Returns cos(old leaked template, new template) and the new version."""
        old_vec = self.T.unpack(self.vault.get(self.rid(name), "ctemplate"))[0]
        ver = self.enroll(name, emb)
        new_vec = self.T.unpack(self.vault.get(self.rid(name), "ctemplate"))[0]
        return float(old_vec @ new_vec), ver

    def close(self):
        self._cache.clear()
        self.vault.lock()
        self.vault.db.close()


def open_store(vdir, reset=False, tries=3):
    """Open (or create) the test vault. Wrong passphrase -> asked again (up to `tries`); --reset-vault wipes it."""
    vdir = Path(vdir)
    if reset and vdir.exists():
        if input(f"Delete the test vault '{vdir}' and all enrolled people? Type yes: ").strip().lower() == "yes":
            shutil.rmtree(vdir, ignore_errors=True); print("vault deleted - a new one will be created")
        else:
            sys.exit("cancelled")
    vdir.mkdir(exist_ok=True)
    kf = vdir / "master.key"                      # local TEST only: in production the key must NOT live next to the vault
    if not kf.exists():
        kf.write_bytes(os.urandom(32))
        try: os.chmod(kf, 0o600)
        except Exception: pass
    env = os.environ.get("SENTINEL_VAULT_PASSPHRASE")
    existing = (vdir / "vault.db").exists()
    for attempt in range(tries):
        pw = env if (env and attempt == 0) else getpass.getpass(
            "Vault passphrase (existing vault - type the one you used before): " if existing else "Choose a vault passphrase (new vault): ")
        try:
            return CamStore(vdir, pw, kf.read_bytes())
        except VaultError:
            print(f"wrong passphrase ({attempt + 1}/{tries})")
    sys.exit("Could not open the vault. Forgot the passphrase? Start fresh with:  .\\run_cam_test.bat --reset-vault  (this deletes the enrolled people)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", default=str(Path(__file__).resolve().parent))
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"])
    ap.add_argument("--dataset", default=None, help="operating point to use (default: the bundle's default dataset)")
    ap.add_argument("--threshold", type=float, default=None, help="override the frozen cosine threshold")
    ap.add_argument("--vault", default="cam_vault")
    ap.add_argument("--reset-vault", action="store_true", help="delete the test vault (all enrolled people) and start fresh")
    ap.add_argument("--every", type=int, default=4, help="process every N-th frame (raise it if the video lags with many faces)")
    ap.add_argument("--max-faces", type=int, default=6, help="maximum faces recognised per frame (largest first)")
    ap.add_argument("--min-score", type=float, default=0.5, help="minimum detector confidence for a face to be used")
    ap.add_argument("--backend", default="auto", choices=["auto", "dshow", "msmf", "default"], help="Windows camera backend (try dshow if the picture is black)")
    ap.add_argument("--list", action="store_true", help="probe camera indexes 0-5 and exit")
    ap.add_argument("--no-voice", action="store_true", help="do not speak names aloud")
    ap.add_argument("--cooldown", type=float, default=5.0, help="seconds before the same name is spoken again")
    ap.add_argument("--greeting", default="Hello {name}", help="what to say, e.g. \"{name}\" or \"Welcome {name}\"")
    a = ap.parse_args()

    import cv2

    def open_cam(idx):
        if sys.platform.startswith("win"):
            order = {"auto": [cv2.CAP_DSHOW, cv2.CAP_MSMF, 0], "dshow": [cv2.CAP_DSHOW], "msmf": [cv2.CAP_MSMF], "default": [0]}[a.backend]
        else:
            order = [0]
        for be in order:
            cap = cv2.VideoCapture(idx, be) if be else cv2.VideoCapture(idx)
            if not cap.isOpened():
                cap.release(); continue
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280); cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            best = 0.0
            for _ in range(40):                       # warm-up: first frames are often black
                ok, f = cap.read()
                if ok:
                    best = max(best, float(f.mean()))
                    if best > 8: break
                time.sleep(0.03)
            if best > 8:
                return cap, be, best
            cap.release()
        return None, None, 0.0

    if a.list:
        for i in range(6):
            cap, be, br = open_cam(i)
            print(f"camera {i}:", "OK (brightness %.0f, backend %s)" % (br, be) if cap else "no usable picture")
            if cap: cap.release()
        return
    model = FaceIdentityModel(a.bundle, device=a.device, dataset=a.dataset, threshold=a.threshold)
    thr = model.threshold
    print(f"model loaded | dataset operating point: {model.dataset} | threshold: {thr:.4f}")
    print("Webcam conditions differ from the benchmarks: if you get false rejects/accepts, tune with --threshold.")

    speaker = Speaker(enabled=not a.no_voice, cooldown=a.cooldown, template=a.greeting)

    cap, be, br = open_cam(a.camera)
    if cap is None:
        sys.exit(f"camera {a.camera}: no picture. Close Zoom/Teams/browser tabs using the camera, check Windows Settings > Privacy > Camera "
                 f"(allow desktop apps) and the laptop's camera shutter, then run  .\\run_cam_test.bat --list  to find which camera number works")
    print(f"camera {a.camera} OK (backend {be}, brightness {br:.0f})")

    store = open_store(a.vault, reset=a.reset_vault)

    mode, sel, n_frame, status = "identify", 0, 0, "press e to enrol"
    status_color = AMBER
    results = []                                  # per face: (bbox, label, colour) - redrawn on every frame
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        n_frame += 1
        names = store.names()
        sel = min(sel, max(0, len(names) - 1))
        if n_frame % a.every == 0:
            faces = embed_faces(model, frame, a.min_score, a.max_faces)
            results, hits = [], []
            for bb, emb, _ds in faces:
                if not names:
                    results.append((bb, "not enrolled", AMBER))
                elif mode == "identify":
                    who, best_id, s = store.identify(emb, thr)
                    if who:
                        results.append((bb, f"{who} {s:.2f}", GREEN)); hits.append(who)
                    else:
                        results.append((bb, f"UNKNOWN {s:.2f}", RED))
                else:
                    acc, s = store.verify(names[sel], emb, thr)
                    results.append((bb, f"{'ACCEPT' if acc else 'REJECT'} {names[sel]} {s:.2f}", GREEN if acc else RED))
                    if acc:
                        hits.append(names[sel])
            if not faces:
                status, status_color = "no face", AMBER
            elif not names:
                status, status_color = "no one enrolled - press e", AMBER
            else:
                who_txt = ", ".join(dict.fromkeys(hits)) if hits else "nobody recognised"
                unk = len(faces) - len(hits)
                status = f"{len(faces)} face(s): {who_txt}" + (f"  (+{unk} unknown)" if hits and unk > 0 else "")
                status_color = GREEN if hits else RED
            for who in dict.fromkeys(hits):       # greet every recognised person (cooldown per name)
                speaker.say_name(who)
        for bb, label, col in results:
            x1, y1, x2, y2 = [int(v) for v in bb]
            cv2.rectangle(frame, (x1, y1), (x2, y2), col, 2)
            cv2.putText(frame, label, (x1, max(22, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.9, col, 2)
        cv2.putText(frame, status, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
        cv2.putText(frame, f"mode: {mode} | voice: {'on' if speaker.enabled and speaker.available else 'off'} | enrolled: {', '.join(names) or '-'} | e=enrol i=mode n=next r=revoke v=voice q=quit",
                    (10, frame.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
        cv2.imshow("Sentinel live test", frame)
        k = cv2.waitKey(1) & 0xFF
        if k == ord("q"):
            break
        elif k == ord("i"):
            mode = "identify" if mode == "verify" else "verify"
        elif k == ord("v"):
            speaker.toggle()
        elif k == ord("n") and names:
            sel = (sel + 1) % len(names)
        elif k in (ord("e"), ord("r")):
            if k == ord("r") and not names:
                continue
            name = input("Name to enrol: ").strip() if k == ord("e") else names[sel]
            if not name:
                continue
            embs = []
            t0 = time.time()
            while len(embs) < 5 and time.time() - t0 < 15:
                ok, f = cap.read()
                if not ok:
                    break
                faces = embed_faces(model, f, a.min_score, a.max_faces)
                if faces:                         # enrol the LARGEST face (first in the list)
                    bb, e, _ = faces[0]
                    embs.append(e)
                    cv2.rectangle(f, (int(bb[0]), int(bb[1])), (int(bb[2]), int(bb[3])), (0, 255, 255), 2)
                cv2.putText(f, f"capturing {len(embs)}/5 - only the person enrolling should be closest to the camera", (10, 28),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                cv2.imshow("Sentinel live test", f); cv2.waitKey(1)
            if len(embs) < 3:
                status, status_color = "enrolment failed: face not found", AMBER
                continue
            m = np.mean(embs, axis=0); m /= np.linalg.norm(m)
            if k == ord("e"):
                v = store.enroll(name, m)
                status, status_color = f"enrolled '{name}' (template version {v})", GREEN
                speaker.say_now(f"Hello {name}, you are now enrolled")
                speaker.last[name] = time.time()   # don't repeat the greeting a second later
            else:
                c, v = store.revoke(name, m)
                status, status_color = f"REVOKED '{name}' -> v{v}; old-vs-new template cos = {c:.3f} (~0 = old template useless)", GREEN
            print(status)
            results = []
    cap.release(); cv2.destroyAllWindows(); store.close()


if __name__ == "__main__":
    main()
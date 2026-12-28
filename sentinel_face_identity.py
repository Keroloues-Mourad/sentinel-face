# %% [markdown]
# # Sentinel Face Identity - full pipeline (GPU auto-detected, CPU fallback, scales to very large datasets)
#
# Download -> index -> embed (InsightFace buffalo_l, resumable, multi-process) ->
# identity-disjoint calibration/test protocol (frozen threshold) -> verification (1:1) +
# identification (1:N, open-set) -> ML-KEM-768 / HKDF / AES-256-GCM template vault -> audit report.

# %%
# ============================================================
# 0. IMPORTS AND CONFIGURATION
# ============================================================
from __future__ import annotations

import os, sys, io, re, json, time, math, gzip, shutil, sqlite3, hashlib, tarfile, zipfile, struct
import secrets, getpass, platform, subprocess, warnings, base64, itertools
from dataclasses import dataclass, field, asdict
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

try:
    from tqdm.auto import tqdm
except Exception:                                   # tqdm is optional
    def tqdm(x=None, **k):
        return x if x is not None else _NoBar()
    class _NoBar:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def update(self, *a): pass
        def close(self): pass
        def set_postfix(self, *a, **k): pass

PROTOCOL_VERSION = "sentinel-face-identity-v2"
EMB_DIM = 512
IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".pgm", ".ppm", ".tif", ".tiff", ".webp", ".gif"}
NON_IMAGE_EXT = {".txt", ".md", ".csv", ".json", ".zip", ".html", ".py", ".mat", ".db", ".xml", ".pdf", ".tgz", ".gz"}
ST_PENDING, ST_OK, ST_NO_FACE, ST_DECODE_FAIL, ST_ERROR = 0, 1, 2, 3, 4
ST_NAMES = {0: "PENDING", 1: "OK", 2: "NO_FACE", 3: "DECODE_FAIL", 4: "ERROR"}


@dataclass
class Config:
    # ---- locations -------------------------------------------------------
    work_dir: str = "./sentinel_work"            # embeddings, manifests, results, vault
    data_dir: str = ""                           # raw downloads; default = <work_dir>/raw
    # ---- datasets --------------------------------------------------------
    # built-in: "lfw", "orl" (original Yale mirror is dead); "kaggle:owner/slug"; "local:/path/to/identity_folders"
    datasets: list = field(default_factory=lambda: ["lfw", "orl"])
    custom_datasets: dict = field(default_factory=dict)   # name -> spec (see REGISTRY)
    # ---- subsampling for HUGE datasets (applied before embedding) --------
    max_identities: int | None = None
    max_images_per_identity: int | None = None
    max_images: int | None = None
    min_images_per_identity: int = 2
    # ---- embedding extraction -------------------------------------------
    embedder: str = "insightface"                # "insightface" | "fake" (self-test only)
    device: str = "auto"                         # "auto" (GPU if usable, else CPU) | "cuda" | "cpu"
    rec_batch: int = 32                          # recognition batch size inside each chunk (GPU benefits most)
    mode: str = "detect"                         # "detect" or "aligned112" (pre-aligned 112x112 crops, no detector)
    det_size: tuple = (640, 640)                 # use (320, 320) for ~3x faster CPU detection
    det_thresh: float = 0.5
    face_select: str = "center"                  # "center" = area minus centre-offset penalty (InsightFace's own rule), "largest"
    min_det_score: float = 0.0                   # detections below this are excluded (counted as NO_FACE); 0 = keep all
    retry_below: float = 0.6                     # if the best detection scores below this, also try the padded image and keep the better one
    min_side_upscale: int = 200                  # images smaller than this are upscaled before detection
    n_workers: int = 0                           # 0 = all cores
    chunk: int = 32
    model_root: str = ""                         # default = <work_dir>/insightface
    fake_noise: float = 1.2                      # only used by embedder="fake"
    # ---- protocol --------------------------------------------------------
    seed: int = 42
    cal_fraction: float = 0.5                    # identity-disjoint calibration share
    unknown_fraction: float = 0.2                # share of test identities NOT enrolled (open-set)
    max_genuine_per_identity: int = 50
    n_impostor_pairs: int = 1_000_000
    target_far: float = 1e-3                     # operating point chosen on calibration only
    n_boot: int = 200
    overwrite_frozen: bool = False
    # ---- vault -----------------------------------------------------------
    vault_passphrase_env: str = "SENTINEL_VAULT_PASSPHRASE"
    vault_templates_per_identity: int = 1
    vault_store_images: bool = False
    vault_demo_probes: int = 2000

    def __post_init__(self):
        self.work_dir = str(Path(self.work_dir))
        if not self.data_dir:
            self.data_dir = str(Path(self.work_dir) / "raw")
        if not self.model_root:
            self.model_root = str(Path(self.work_dir) / "insightface")
        # "local:/path" and "kaggle:owner/slug" become filesystem-safe aliases (they are used in result file names)
        names = []
        for d in self.datasets:
            if d.startswith(("local:", "kaggle:")) and d not in self.custom_datasets:
                kind, _, rest = d.partition(":")
                alias = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(rest).name if kind == "local" else rest).strip("_") or kind
                self.custom_datasets[alias] = ({"kind": "local", "path": rest} if kind == "local"
                                               else {"kind": "kaggle", "slug": rest})
                d = alias
            names.append(d)
        self.datasets = names
        if self.n_workers <= 0:
            cores = os.cpu_count() or 1
            # one GPU is shared by all workers: a few workers keep it busy without exhausting GPU memory
            self.n_workers = min(4, cores) if resolve_device(self.device, quiet=True) == "cuda" else cores


# ---------------------------------------------------------------------
# Dataset registry. URLs marked (sklearn) are the ones scikit-learn ships with SHA-256 checksums.
# Other URLs are best-effort mirrors: if they are down, the code tells you where to drop the files.
# ---------------------------------------------------------------------
REGISTRY = {
    "lfw": dict(
        kind="url", filename="lfw.tgz",
        urls=[("https://ndownloader.figshare.com/files/5976018",
               "055f7d9c632d7370e6fb4afc7468d40f970c34a80d4c6f50ffec63f5a8d536c0"),   # (sklearn)
              ("http://vis-www.cs.umass.edu/lfw/lfw.tgz", None)],
    ),
    "orl": dict(
        kind="url", filename="att_faces.zip",
        urls=[("https://www.cl.cam.ac.uk/research/dtg/attarchive/pub/data/att_faces.zip", None)],
        fallback="olivetti",       # 64x64 ORL via scikit-learn (checksummed), used only if the original is unreachable
    ),
}
# Examples of HUGE datasets (verify the slug on kaggle.com; needs ~/.kaggle/kaggle.json):
#   custom_datasets={"casia": {"kind": "kaggle", "slug": "debarghamitraroy/casia-webface"}}
#   custom_datasets={"vggface2": {"kind": "kaggle", "slug": "hearfool/vggface2"}}
#   custom_datasets={"mine": {"kind": "local", "path": "/data/faces_by_identity"}}     # any folder/identity/*.jpg


def _log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def gpu_available():
    """True only if onnxruntime has the CUDA provider AND nvidia-smi sees a GPU (no CUDA context is created)."""
    try:
        import onnxruntime as ort
        if "CUDAExecutionProvider" not in ort.get_available_providers():
            return False
    except Exception:
        return False
    exe = shutil.which("nvidia-smi")
    if not exe:
        return False
    try:
        return subprocess.run([exe, "-L"], capture_output=True, timeout=30).returncode == 0
    except Exception:
        return False


def resolve_device(device, quiet=False):
    if device == "cpu":
        return "cpu"
    ok = gpu_available()
    if device == "cuda" and not ok and not quiet:
        _log("WARNING: device='cuda' requested but no usable GPU / onnxruntime-gpu found -> falling back to CPU")
    return "cuda" if ok else "cpu"


def sha256_file(path, block=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(block)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def sha256_text(items):
    h = hashlib.sha256()
    for x in items:
        h.update(str(x).encode("utf-8")); h.update(b"\n")
    return h.hexdigest()


def utc_now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def ds_dir(cfg, name):
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", name)
    d = Path(cfg.work_dir) / "datasets" / safe
    d.mkdir(parents=True, exist_ok=True)
    return d


def resolve_spec(cfg, name):
    if name in cfg.custom_datasets:
        spec = dict(cfg.custom_datasets[name])
    elif name in REGISTRY:
        spec = dict(REGISTRY[name])
    elif name.startswith("local:"):
        spec = {"kind": "local", "path": name[6:]}
    elif name.startswith("kaggle:"):
        spec = {"kind": "kaggle", "slug": name[7:]}
    else:
        raise KeyError(f"Unknown dataset '{name}'. Use lfw/orl, 'kaggle:owner/slug', 'local:/path', or custom_datasets.")
    return spec


# %%
# ============================================================
# 1. DOWNLOAD + SAFE EXTRACTION (resumable)
# ============================================================
def download_file(url, dest, sha256=None, retries=5, timeout=60):
    import requests
    dest = Path(dest); dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    if dest.exists() and (sha256 is None or sha256_file(dest) == sha256):
        return dest
    last = None
    for attempt in range(1, retries + 1):
        try:
            pos = part.stat().st_size if part.exists() else 0
            headers = {"Range": f"bytes={pos}-"} if pos else {}
            with requests.get(url, stream=True, headers=headers, timeout=timeout, allow_redirects=True) as r:
                if r.status_code == 416:                      # already complete
                    pos = part.stat().st_size
                elif r.status_code in (200, 206):
                    if r.status_code == 200 and pos:          # server ignored Range -> restart
                        pos = 0; part.unlink()
                    total = int(r.headers.get("content-length", 0)) + pos
                    with open(part, "ab") as f, tqdm(total=total or None, initial=pos, unit="B",
                                                       unit_scale=True, desc=dest.name) as bar:
                        for blk in r.iter_content(1 << 20):
                            if blk:
                                f.write(blk); bar.update(len(blk))
                else:
                    raise RuntimeError(f"HTTP {r.status_code}")
            part.rename(dest)
            if sha256 and sha256_file(dest) != sha256:
                dest.unlink()
                raise RuntimeError("SHA-256 mismatch")
            return dest
        except Exception as e:                                # network hiccup -> retry with backoff
            last = e
            _log(f"download attempt {attempt}/{retries} failed: {e}")
            time.sleep(min(30, 2 ** attempt))
    raise RuntimeError(f"Could not download {url}: {last}")


def safe_extract(archive, out_dir):
    archive, out_dir = Path(archive), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    base = out_dir.resolve()

    def inside(p):
        return str((base / p).resolve()).startswith(str(base))

    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z:
            names = z.namelist()
            bad = [n for n in names if not inside(n)]
            if bad:
                raise RuntimeError(f"Unsafe path in archive: {bad[0]}")
            z.extractall(out_dir)
    else:
        with tarfile.open(archive, "r:*") as t:
            members = t.getmembers()
            bad = [m.name for m in members if not inside(m.name) or m.issym() or m.islnk()]
            if bad:
                raise RuntimeError(f"Unsafe member in archive: {bad[0]}")
            t.extractall(out_dir, members=members)


def _prepare_olivetti(dest):
    """ORL fallback: scikit-learn's Olivetti copy (400 images, 40 subjects, 64x64)."""
    import cv2
    from sklearn.datasets import fetch_olivetti_faces
    d = fetch_olivetti_faces(data_home=str(Path(dest) / "_sk"), download_if_missing=True)
    imgs, tgt = d.images, d.target
    for i, (im, t) in enumerate(zip(imgs, tgt)):
        p = Path(dest) / f"s{int(t) + 1:02d}"
        p.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(p / f"{i % 10 + 1}.png"), (im * 255).astype(np.uint8))
    _log("WARNING: using the 64x64 Olivetti copy of ORL (original archive unreachable).")


def _cap(cfg, spec, key):
    """Per-dataset override (spec) beats the global Config value."""
    return spec.get(key, getattr(cfg, key))


def _download_kaggle(slug, dest):
    """Return the folder holding the dataset. Order: attached Kaggle input -> kagglehub -> kaggle CLI."""
    base = slug.split("/")[-1]
    for cand in (Path("/kaggle/input") / base, Path("/kaggle/input") / base.lower()):
        if cand.exists():
            _log(f"kaggle:{slug} -> using attached input {cand}")
            return cand
    try:
        import kagglehub
    except Exception:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "kagglehub"], check=True,
                       env={**os.environ, "PIP_BREAK_SYSTEM_PACKAGES": "1"})
        import kagglehub
    try:
        p = Path(kagglehub.dataset_download(slug))
        _log(f"kaggle:{slug} -> {p}")
        return p
    except Exception as e:
        _log(f"kagglehub failed for {slug} ({type(e).__name__}: {e}); trying the kaggle CLI")
    if not (Path.home() / ".kaggle" / "kaggle.json").exists() and not os.environ.get("KAGGLE_KEY"):
        raise RuntimeError(f"Could not fetch '{slug}'. Attach it via Add Input, or set Kaggle credentials.")
    subprocess.run(["kaggle", "datasets", "download", "-d", slug, "-p", str(dest), "--unzip"], check=True)
    return Path(dest)


def _safe_name(x):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(x)).strip("_") or "unknown"


def _download_hf(cfg, spec, out):
    """Hugging Face image dataset (image + label columns) -> identity folders (seeded subset, raw bytes)."""
    from datasets import load_dataset, Image as HFImage, ClassLabel
    tok = os.environ.get("HF_TOKEN") or None
    ds = load_dataset(spec["repo"], spec.get("config"), split=spec.get("split", "train"), token=tok)
    feats = ds.features
    img_col = spec.get("image_col") or next((k for k, v in feats.items() if isinstance(v, HFImage)), None)
    lab_col = spec.get("label_col") or next((k for k, v in feats.items() if isinstance(v, ClassLabel)), None) \
        or next((k for k in ("label", "identity", "name", "celebrity", "person", "class", "id", "labels") if k in feats), None)
    if img_col is None or lab_col is None:
        raise RuntimeError(f"{spec['repo']}: cannot find image/label columns in {list(feats)} - set image_col/label_col in the spec")
    _log(f"[hf] {spec['repo']}: {len(ds):,} rows, image_col={img_col!r}, label_col={lab_col!r}")
    labels = ds[lab_col]
    lab_feat = feats[lab_col]
    names = (lambda v: lab_feat.int2str(int(v))) if isinstance(lab_feat, ClassLabel) else (lambda v: str(v))
    arr = np.asarray([names(v) for v in labels], dtype=object)
    ids, cnt = np.unique(arr, return_counts=True)
    ids = ids[cnt >= cfg.min_images_per_identity]
    rng = np.random.default_rng(cfg.seed)
    max_id = _cap(cfg, spec, "max_identities")
    if max_id and len(ids) > max_id:
        ids = np.sort(rng.choice(ids, max_id, replace=False))
    max_per = _cap(cfg, spec, "max_images_per_identity")
    keep = []
    for ident in ids:
        ix = np.flatnonzero(arr == ident)
        if max_per and len(ix) > max_per:
            ix = np.sort(rng.choice(ix, max_per, replace=False))
        keep.extend(ix.tolist())
    keep = sorted(keep)
    _log(f"[hf] using {len(ids):,} identities / {len(keep):,} images")
    sub = ds.select(keep).cast_column(img_col, HFImage(decode=False))
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    seen = {}
    for pos, row in enumerate(tqdm(sub, total=len(sub), desc="write images", unit="img")):
        ident = _safe_name(arr[keep[pos]])
        d = out / ident
        d.mkdir(exist_ok=True)
        n = seen.get(ident, 0); seen[ident] = n + 1
        im = row[img_col]
        data = im.get("bytes") if isinstance(im, dict) else None
        if data is None and isinstance(im, dict) and im.get("path"):
            data = Path(im["path"]).read_bytes()
        (d / f"{n}.jpg").write_bytes(data)
    (out / ".converted").write_text(utc_now())
    return out


def prepare_dataset(cfg, name):
    """Return the folder that contains identity/<image> files (downloads + extracts/converts on first use)."""
    spec = resolve_spec(cfg, name)
    if spec["kind"] == "local":
        root = Path(spec["path"])
        if not root.exists():
            raise FileNotFoundError(root)
        return root, spec
    raw = Path(cfg.data_dir) / re.sub(r"[^A-Za-z0-9_.-]+", "_", name)
    marker, rootfile = raw / ".prepared", raw / ".root"
    if marker.exists():
        return (Path(rootfile.read_text()) if rootfile.exists() else raw), spec
    raw.mkdir(parents=True, exist_ok=True)
    root = raw
    if spec["kind"] == "kaggle":
        src = _download_kaggle(spec["slug"], raw)
        rec = find_rec([src])
        if rec is not None:                                   # InsightFace-style RecordIO pack
            root = convert_mxnet_rec(rec, raw / "_folders", _cap(cfg, spec, "max_identities"),
                                     _cap(cfg, spec, "max_images_per_identity"), cfg.min_images_per_identity, cfg.seed)
        else:
            root = Path(src)
    elif spec["kind"] == "hf":
        root = _download_hf(cfg, spec, raw / "_folders")
    elif spec["kind"] == "url":
        ok = False
        errors = []
        for url, sha in spec["urls"]:
            try:
                arc = download_file(url, raw / spec["filename"], sha)
                _log("extracting", arc.name)
                safe_extract(arc, raw)
                ok = True
                break
            except Exception as e:
                errors.append(f"{url}: {e}")
        if not ok and spec.get("fallback") == "olivetti":
            _prepare_olivetti(raw); ok = True
        if not ok:
            raise RuntimeError(
                f"Could not download '{name}'.\n  " + "\n  ".join(errors) +
                f"\nManual option: download the dataset yourself, extract it into\n  {raw}\n"
                f"(identity folders), create an empty file {marker} and rerun.")
    else:
        raise ValueError(spec)
    if root != raw:
        rootfile.write_text(str(root))
    marker.write_text(utc_now())
    return root, spec


# %%
# ============================================================
# 1b. MXNet RecordIO (.rec/.idx) -> identity folders   (pure Python, no mxnet needed)
#     CASIA-WebFace / MS1M / VGGFace2 "faces_*_112x112" packs from InsightFace use this format.
# ============================================================
def find_rec(search_roots, name="train.rec"):
    for r in search_roots:
        r = Path(r)
        if r.exists():
            hits = sorted(r.rglob(name)) or sorted(r.rglob("*.rec"))
            if hits:
                return hits[0]
    return None


def _scan_rec(rec_path):
    """Sequentially walk a RecordIO file; return (offsets, flags, labels) without reading image bytes."""
    offs, flags, labels = [], [], []
    size = os.path.getsize(rec_path)
    with open(rec_path, "rb") as f:
        pos = 0
        while pos + 8 <= size:
            f.seek(pos)
            head = f.read(8)
            magic, lrec = struct.unpack("<II", head)
            if magic != 0xCED7230A:
                raise RuntimeError(f"bad RecordIO magic at byte {pos}")
            cflag, length = lrec >> 29, lrec & ((1 << 29) - 1)
            if cflag != 0:
                raise RuntimeError("multi-part RecordIO records are not supported")
            ih = f.read(24)
            flag, label = struct.unpack("<If", ih[:8])
            if flag > 0:
                label = struct.unpack("<f", f.read(4))[0]       # first element of the label vector
            offs.append(pos); flags.append(flag); labels.append(label)
            pos += 8 + ((length + 3) // 4) * 4
    return np.asarray(offs, dtype=np.int64), np.asarray(flags), np.asarray(labels, dtype=np.float64)


def _read_rec_jpeg(f, pos):
    f.seek(pos)
    magic, lrec = struct.unpack("<II", f.read(8))
    length = lrec & ((1 << 29) - 1)
    data = f.read(length)
    flag = struct.unpack("<I", data[:4])[0]
    return data[24 + 4 * flag:]


def convert_mxnet_rec(rec_path, out_dir, max_identities=1000, max_images_per_identity=20, min_images=2, seed=42):
    """Write a seeded identity subset of a .rec pack as out_dir/<identity>/<n>.jpg (raw bytes, no re-encode)."""
    out_dir = Path(out_dir)
    done = out_dir / ".converted"
    if done.exists():
        _log(f"[rec] already converted: {out_dir}")
        return out_dir
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    _log(f"[rec] scanning {rec_path} ...")
    offs, flags, labels = _scan_rec(rec_path)
    sel = np.arange(len(offs))
    if flags[0] > 0:                                          # InsightFace header record: label[0] = end of image range
        with open(rec_path, "rb") as f:
            f.seek(int(offs[0]) + 8 + 24)
            first = struct.unpack("<f", f.read(4))[0]
        sel = np.arange(1, min(int(first), len(offs)))
    lab = labels[sel].astype(np.int64)
    ids, cnt = np.unique(lab, return_counts=True)
    ids = ids[cnt >= min_images]
    rng = np.random.default_rng(seed)
    if max_identities and len(ids) > max_identities:
        ids = np.sort(rng.choice(ids, max_identities, replace=False))
    _log(f"[rec] {len(sel):,} images / {len(np.unique(lab)):,} identities in pack -> using {len(ids):,} identities")
    keep_ids = set(ids.tolist())
    by_id = {}
    for k, l in zip(sel, lab):
        if int(l) in keep_ids:
            by_id.setdefault(int(l), []).append(int(k))
    n = 0
    with open(rec_path, "rb") as f:
        for ident, ks in tqdm(by_id.items(), desc="write jpgs", unit="id"):
            ks = np.asarray(ks)
            if max_images_per_identity and len(ks) > max_images_per_identity:
                ks = rng.choice(ks, max_images_per_identity, replace=False)
            d = out_dir / f"id_{ident:06d}"
            d.mkdir()
            for j, k in enumerate(sorted(ks)):
                (d / f"{j}.jpg").write_bytes(_read_rec_jpeg(f, int(offs[k]))); n += 1
    done.write_text(utc_now())
    _log(f"[rec] wrote {n:,} images in {len(by_id):,} identity folders -> {out_dir}")
    return out_dir


# %%
# ============================================================
# 2. INDEXING (manifest) - scales to millions of files
# ============================================================
def build_manifest(cfg, name, root, spec):
    d = ds_dir(cfg, name)
    mpath = d / "manifest.csv.gz"
    if mpath.exists():
        return pd.read_csv(mpath, dtype={"identity": str})
    root = Path(root)
    rx = re.compile(spec["identity_regex"]) if spec.get("identity_regex") else None
    any_file = bool(spec.get("any_file"))
    rows = []
    _log(f"[{name}] scanning {root} ...")
    for dp, dn, fn in os.walk(root):
        dn[:] = [x for x in dn if not x.startswith(".") and x != "__MACOSX" and x != "_sk"]
        for f in fn:
            if f.startswith("."):
                continue
            ext = os.path.splitext(f)[1].lower()
            if ext in IMG_EXT or (any_file and ext not in NON_IMAGE_EXT):
                p = os.path.join(dp, f)
                rel = os.path.relpath(p, root)
                if rx is not None:
                    m = rx.search(os.path.splitext(f)[0] if not ext in IMG_EXT else f)
                    if not m:
                        continue
                    ident = m.group(1)
                else:
                    parts = Path(rel).parts
                    if len(parts) < 2:
                        continue
                    ident = parts[-2]
                rows.append((rel.replace("\\", "/"), ident))
    df = pd.DataFrame(rows, columns=["relpath", "identity"]).sort_values("relpath").reset_index(drop=True)
    if df.empty:
        raise RuntimeError(f"[{name}] no images found under {root}")
    # ---- optional subsampling (deterministic) for huge datasets ----
    rng = np.random.default_rng(cfg.seed)
    cnt = df.groupby("identity").size()
    keep_ids = cnt[cnt >= cfg.min_images_per_identity].index.to_numpy()
    keep_ids = np.sort(keep_ids)
    max_id, max_per, max_img = (_cap(cfg, spec, k) for k in ("max_identities", "max_images_per_identity", "max_images"))
    if max_id and len(keep_ids) > max_id:
        keep_ids = np.sort(rng.choice(keep_ids, max_id, replace=False))
    df = df[df.identity.isin(set(keep_ids))]
    if len(keep_ids) < 2:
        raise RuntimeError(f"[{name}] only {len(keep_ids)} identity folder(s) with >= {cfg.min_images_per_identity} images under {root}. "
                           f"The dataset must be laid out as <identity>/<image>.jpg")
    if max_per:
        # pandas>=3 drops grouping columns inside groupby.apply -> use a seeded random rank instead
        _r = np.random.default_rng(cfg.seed).random(len(df))
        df = df.assign(_r=_r)
        df = df[df.groupby("identity")["_r"].rank(method="first") <= max_per].drop(columns="_r")
    if max_img and len(df) > max_img:
        df = df.sample(max_img, random_state=cfg.seed)
    df = df.sort_values("relpath").reset_index(drop=True)
    df.insert(0, "uid", np.arange(len(df)))
    df.to_csv(mpath, index=False, compression="gzip")
    (d / "meta.json").write_text(json.dumps({
        "name": name, "root": str(Path(root).resolve()), "n_images": int(len(df)),
        "n_identities": int(df.identity.nunique()), "created": utc_now(),
        "manifest_sha256": sha256_file(mpath)}, indent=2))
    _log(f"[{name}] manifest: {len(df):,} images, {df.identity.nunique():,} identities")
    return df


def dataset_root(cfg, name):
    return Path(json.loads((ds_dir(cfg, name) / "meta.json").read_text())["root"])


# %%
# ============================================================
# 3. EMBEDDING EXTRACTION (InsightFace buffalo_l) - parallel, resumable, memory-mapped
# ============================================================
def read_image_bgr(path):
    import cv2
    try:
        raw = np.fromfile(path, dtype=np.uint8)
        img = cv2.imdecode(raw, cv2.IMREAD_COLOR) if raw.size else None
    except Exception:
        img = None
    if img is None:                                           # GIF / odd formats (original Yale)
        try:
            from PIL import Image
            with Image.open(path) as im:
                img = cv2.cvtColor(np.array(im.convert("RGB")), cv2.COLOR_RGB2BGR)
        except Exception:
            return None
    return img


class InsightEmbedder:
    """InsightFace buffalo_l. Detection runs per image; recognition is batched (big win on GPU)."""

    def __init__(self, cfg, threads=1):
        import onnxruntime as ort
        from insightface.app import FaceAnalysis
        self.cfg = cfg
        so = ort.SessionOptions()
        so.intra_op_num_threads = int(threads); so.inter_op_num_threads = 1
        self.device = resolve_device(cfg.device)
        providers = ["CUDAExecutionProvider", "CPUExecutionProvider"] if self.device == "cuda" else ["CPUExecutionProvider"]
        ctx = 0 if self.device == "cuda" else -1
        if cfg.mode == "aligned112":                       # recognition model only (no detector loaded)
            from insightface.model_zoo import get_model
            self.app = None
            self.rec = get_model(str(Path(cfg.model_root) / "models" / "buffalo_l" / "w600k_r50.onnx"),
                                 providers=providers, sess_options=so)
            self.rec.prepare(ctx_id=ctx)
        else:
            self.app = FaceAnalysis(name="buffalo_l", root=cfg.model_root, allowed_modules=["detection", "recognition"],
                                    providers=providers, sess_options=so)
            self.app.prepare(ctx_id=ctx, det_thresh=cfg.det_thresh, det_size=tuple(cfg.det_size))
            self.rec = self.app.models["recognition"]
        self.active_provider = self.rec.session.get_providers()[0]
        if self.device == "cuda" and self.active_provider != "CUDAExecutionProvider":
            _log("WARNING: GPU requested but ONNX Runtime is executing on", self.active_provider,
                 "- check that onnxruntime-gpu matches the CUDA version")

    def _pick(self, bboxes, shape):
        """Index of the face to use. LFW-style labels refer to the CENTRAL face, so 'center' ranks by
        area - 2*offset^2 (same rule as insightface's max_num ranking) instead of plain largest area."""
        areas = (bboxes[:, 2] - bboxes[:, 0]) * (bboxes[:, 3] - bboxes[:, 1])
        if self.cfg.face_select == "largest":
            return int(np.argmax(areas))
        h, w = shape[:2]
        dx = (bboxes[:, 0] + bboxes[:, 2]) / 2 - w / 2
        dy = (bboxes[:, 1] + bboxes[:, 3]) / 2 - h / 2
        return int(np.argmax(areas - 2.0 * (dx * dx + dy * dy)))

    # -- detection: upscale small images; if the best detection is weak also try a border-padded copy, keep the better
    def _find_face(self, img):
        import cv2
        from insightface.utils import face_align
        h, w = img.shape[:2]
        s = self.cfg.min_side_upscale
        base = cv2.resize(img, None, fx=s / min(h, w), fy=s / min(h, w), interpolation=cv2.INTER_CUBIC) if min(h, w) < s else img
        pad = int(0.4 * max(base.shape[:2]))
        best = None
        for v in (base, cv2.copyMakeBorder(base, pad, pad, pad, pad, cv2.BORDER_REPLICATE)):
            bboxes, kpss = self.app.det_model.detect(v, max_num=0, metric="default")
            if bboxes is None or not len(bboxes) or kpss is None:
                continue
            k = self._pick(bboxes, v.shape)
            sc = float(bboxes[k, 4])
            if best is None or sc > best[1]:
                best = (face_align.norm_crop(v, kpss[k], 112), sc)
            if best[1] >= self.cfg.retry_below:
                break
        if best is None or best[1] < self.cfg.min_det_score:
            return None
        return best

    def embed_batch_bgr(self, imgs):
        import cv2
        out = [(ST_DECODE_FAIL, 0.0, None)] * len(imgs)
        crops, idx, scores = [], [], []
        for i, img in enumerate(imgs):
            if img is None:
                continue
            try:
                if self.cfg.mode == "aligned112":
                    crops.append(cv2.resize(img, (112, 112), interpolation=cv2.INTER_AREA)); idx.append(i); scores.append(1.0)
                else:
                    r = self._find_face(img)
                    if r is None:
                        out[i] = (ST_NO_FACE, 0.0, None)
                    else:
                        crops.append(r[0]); idx.append(i); scores.append(r[1])
            except Exception:
                out[i] = (ST_ERROR, 0.0, None)
        B = max(1, int(self.cfg.rec_batch))
        for s0 in range(0, len(crops), B):
            try:
                F = np.asarray(self.rec.get_feat(crops[s0:s0 + B]), dtype=np.float32).reshape(len(crops[s0:s0 + B]), -1)
                F /= (np.linalg.norm(F, axis=1, keepdims=True) + 1e-12)
                for j, f in enumerate(F):
                    out[idx[s0 + j]] = (ST_OK, scores[s0 + j], f)
            except Exception:
                for j in range(len(crops[s0:s0 + B])):
                    out[idx[s0 + j]] = (ST_ERROR, 0.0, None)
        return out

    def batch_paths(self, paths):
        return self.embed_batch_bgr([read_image_bgr(p) for p in paths])

    def __call__(self, path):
        return self.batch_paths([path])[0]


class FakeEmbedder:
    """Deterministic synthetic embedder for self-tests: identity = parent folder name."""
    def __init__(self, cfg, threads=1):
        self.noise = cfg.fake_noise

    def __call__(self, path):
        ident = Path(path).parent.name
        h = int.from_bytes(hashlib.sha256(ident.encode()).digest()[:8], "little")
        hp = int.from_bytes(hashlib.sha256(str(path).encode()).digest()[:8], "little")
        if hp % 50 == 0:
            return ST_NO_FACE, 0.0, None
        c = np.random.default_rng(h).standard_normal(EMB_DIM)
        n = np.random.default_rng(hp).standard_normal(EMB_DIM)
        e = c + self.noise * n
        return ST_OK, 0.9, (e / np.linalg.norm(e)).astype(np.float32)

    def batch_paths(self, paths):
        return [self(p) for p in paths]


def make_embedder(cfg, threads=1):
    return FakeEmbedder(cfg, threads) if cfg.embedder == "fake" else InsightEmbedder(cfg, threads)


def ensure_insightface_models(cfg):
    """buffalo_l is auto-downloaded by InsightFace on first use; pre-fetch it here (resumable) for clarity."""
    root = Path(cfg.model_root) / "models" / "buffalo_l"
    if (root / "w600k_r50.onnx").exists():
        return
    url = "https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_l.zip"
    arc = download_file(url, Path(cfg.model_root) / "buffalo_l.zip")
    root.mkdir(parents=True, exist_ok=True)
    safe_extract(arc, root)


_W = {}


def _init_worker(cfg_dict, paths):
    cfg = Config(**cfg_dict)
    _W["cfg"] = cfg
    _W["root"] = Path(paths["root"])
    _W["rel"] = pd.read_csv(paths["manifest"], usecols=["relpath"])["relpath"].to_numpy()
    _W["emb"] = np.load(paths["emb"], mmap_mode="r+")
    _W["st"] = np.load(paths["status"], mmap_mode="r+")
    _W["sc"] = np.load(paths["score"], mmap_mode="r+")
    _W["embedder"] = make_embedder(cfg, threads=1 if cfg.n_workers > 1 else 0)


def _run_chunk(uids):
    cfg, emb, st, sc = _W["cfg"], _W["emb"], _W["st"], _W["sc"]
    res = _W["embedder"].batch_paths([str(_W["root"] / _W["rel"][u]) for u in uids])
    for u, (s, score, e) in zip(uids, res):
        if e is not None:
            emb[u] = e
        sc[u] = score
        st[u] = s
    emb.flush(); sc.flush(); st.flush()                       # status last -> safe to resume after a crash
    return len(uids)


def extract_embeddings(cfg, name):
    d = ds_dir(cfg, name)
    man = pd.read_csv(d / "manifest.csv.gz", usecols=["uid"])
    n = len(man)
    paths = {"root": str(dataset_root(cfg, name)), "manifest": str(d / "manifest.csv.gz"),
             "emb": str(d / "emb.npy"), "status": str(d / "status.npy"), "score": str(d / "score.npy")}
    if not Path(paths["status"]).exists():
        np.lib.format.open_memmap(paths["emb"], mode="w+", dtype=np.float32, shape=(n, EMB_DIM)).flush()
        np.lib.format.open_memmap(paths["score"], mode="w+", dtype=np.float32, shape=(n,)).flush()
        np.lib.format.open_memmap(paths["status"], mode="w+", dtype=np.uint8, shape=(n,)).flush()
    st = np.load(paths["status"], mmap_mode="r")
    todo = np.flatnonzero(np.asarray(st) == ST_PENDING)
    if len(todo) == 0:
        _log(f"[{name}] embeddings already complete ({n:,} images)")
        return
    if cfg.embedder == "insightface":
        ensure_insightface_models(cfg)
    chunks = [todo[i:i + cfg.chunk] for i in range(0, len(todo), cfg.chunk)]
    _log(f"[{name}] extracting {len(todo):,} of {n:,} images with {cfg.n_workers} worker(s), mode={cfg.mode}, "
         f"device={cfg.device} -> {resolve_device(cfg.device)}")
    t0 = time.time(); done = 0
    cfg_dict = asdict(cfg)
    if cfg.n_workers <= 1:
        _init_worker(cfg_dict, paths)
        with tqdm(total=len(todo), desc=f"embed {name}", unit="img") as bar:
            for c in chunks:
                bar.update(_run_chunk(c))
    else:
        import multiprocessing as mp
        ctx = mp.get_context("fork") if "fork" in mp.get_all_start_methods() else mp.get_context()
        with ctx.Pool(cfg.n_workers, initializer=_init_worker, initargs=(cfg_dict, paths)) as pool:
            with tqdm(total=len(todo), desc=f"embed {name}", unit="img") as bar:
                for k in pool.imap_unordered(_run_chunk, chunks):
                    bar.update(k)
    st = np.load(paths["status"], mmap_mode="r")
    counts = {ST_NAMES[i]: int((np.asarray(st) == i).sum()) for i in range(5)}
    dt = time.time() - t0
    _log(f"[{name}] done in {dt/60:.1f} min ({len(todo)/max(dt,1e-9):.1f} img/s) status={counts}")


def load_valid(cfg, name):
    """Rows with a usable embedding. Returns dict(uid, ident_codes, ident_names, E_mm)."""
    d = ds_dir(cfg, name)
    man = pd.read_csv(d / "manifest.csv.gz", dtype={"identity": str})
    st = np.asarray(np.load(d / "status.npy", mmap_mode="r"))
    ok = np.flatnonzero(st == ST_OK)
    codes, names = pd.factorize(man.identity.to_numpy()[ok], sort=True)
    return {"uid": ok, "codes": codes.astype(np.int64), "names": np.asarray(names, dtype=object),
            "E": np.load(d / "emb.npy", mmap_mode="r"), "manifest": man, "status": st}


def get_emb(V, pos):
    """Embeddings for positions into the valid view (sorted read for memmap speed)."""
    pos = np.asarray(pos)
    order = np.argsort(pos, kind="stable")
    rows = V["E"][V["uid"][pos[order]]]
    out = np.empty_like(rows); out[order] = rows
    return np.asarray(out, dtype=np.float32)


# %%
# ============================================================
# 4. PROTOCOL: identity-disjoint split, pair sampling, scoring, frozen threshold
# ============================================================
def split_identities(V, cfg):
    counts = np.bincount(V["codes"], minlength=len(V["names"]))
    elig = np.flatnonzero(counts >= cfg.min_images_per_identity)
    rng = np.random.default_rng(cfg.seed)
    perm = rng.permutation(elig)
    n_cal = int(round(len(perm) * cfg.cal_fraction))
    cal, test = np.sort(perm[:n_cal]), np.sort(perm[n_cal:])
    # open-set: part of the test identities is never enrolled in the gallery
    rng2 = np.random.default_rng(cfg.seed + 1)
    t_perm = rng2.permutation(test)
    n_unk = int(round(len(t_perm) * cfg.unknown_fraction)) if len(t_perm) >= 5 else 0
    unknown, enrolled = np.sort(t_perm[:n_unk]), np.sort(t_perm[n_unk:])
    assert not (set(cal) & set(test)), "calibration/test identities overlap"
    return {"cal": cal, "test": test, "enrolled": enrolled, "unknown": unknown}


def _groups(codes, ids):
    mask = np.isin(codes, ids)
    pos = np.flatnonzero(mask)
    order = np.argsort(codes[pos], kind="stable")
    pos = pos[order]
    c = codes[pos]
    bounds = np.flatnonzero(np.diff(c)) + 1
    return np.split(pos, bounds), pos


def make_pairs(codes, ids, cfg, seed):
    rng = np.random.default_rng(seed)
    groups, all_pos = _groups(codes, ids)
    ga, gb = [], []
    for g in groups:
        n = len(g)
        total = n * (n - 1) // 2
        if total <= cfg.max_genuine_per_identity:
            i, j = np.triu_indices(n, 1)
        else:
            seen = set()
            while len(seen) < cfg.max_genuine_per_identity:
                i, j = rng.integers(0, n, 2)
                if i != j:
                    seen.add((min(i, j), max(i, j)))
            i, j = map(np.array, zip(*seen))
        ga.append(g[i]); gb.append(g[j])
    ga, gb = np.concatenate(ga), np.concatenate(gb)
    n = len(all_pos)
    sizes = np.array([len(g) for g in groups])
    same_total = int((sizes * (sizes - 1) // 2).sum())
    cross_total = n * (n - 1) // 2 - same_total
    target = min(cfg.n_impostor_pairs, cross_total)
    if n * (n - 1) // 2 <= 25_000_000 and target >= 0.5 * cross_total:     # enumerate exhaustively
        i, j = np.triu_indices(n, 1)
        keep = codes[all_pos[i]] != codes[all_pos[j]]
        i, j = i[keep], j[keep]
        sel = rng.permutation(len(i))[:target]
        ia, ib = all_pos[i[sel]], all_pos[j[sel]]
    else:                                                                  # random sampling, deduplicated
        got = np.empty(0, dtype=np.int64)
        while len(got) < target:
            m = int((target - len(got)) * 1.3) + 1000
            i = rng.integers(0, n, m); j = rng.integers(0, n, m)
            ok = (i != j) & (codes[all_pos[i]] != codes[all_pos[j]])
            a, b = np.minimum(i[ok], j[ok]), np.maximum(i[ok], j[ok])
            got = np.unique(np.concatenate([got, a.astype(np.int64) * n + b]))
        got = rng.permutation(got)[:target]
        ia, ib = all_pos[got // n], all_pos[got % n]
    return (ga, gb), (ia, ib)


def score_pairs(V, a, b, block=50_000):
    out = np.empty(len(a), dtype=np.float32)
    for s in range(0, len(a), block):
        ea, eb = get_emb(V, a[s:s + block]), get_emb(V, b[s:s + block])
        out[s:s + block] = np.einsum("ij,ij->i", ea, eb)
    return out


def threshold_for_far(imp, far):
    """Smallest threshold with FAR <= far on the given impostor scores (accept if score >= thr)."""
    s = np.sort(imp)[::-1]
    k = int(np.floor(far * len(s)))
    resolvable = (far * len(s)) >= 10                         # need >=10 expected false accepts to estimate FAR
    thr = float(np.nextafter(np.float32(s[min(k, len(s) - 1)]), np.float32(np.inf)))
    return thr, bool(resolvable)


def eer_and_threshold(gen, imp):
    from sklearn.metrics import roc_curve
    y = np.r_[np.ones(len(gen)), np.zeros(len(imp))]
    s = np.r_[gen, imp]
    fpr, tpr, thr = roc_curve(y, s, drop_intermediate=True)
    fnr = 1 - tpr
    i = int(np.nanargmin(np.abs(fnr - fpr)))
    return float((fpr[i] + fnr[i]) / 2), float(thr[i])


def clopper_pearson(k, n, alpha=0.05):
    from scipy.stats import beta
    lo = 0.0 if k == 0 else float(beta.ppf(alpha / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1 - alpha / 2, k + 1, n - k))
    return lo, hi


def auc_ci(gen, imp, n_boot, seed, cap=100_000):
    from scipy.stats import rankdata
    rng = np.random.default_rng(seed)
    g0 = gen if len(gen) <= cap else rng.choice(gen, cap, replace=False)
    i0 = imp if len(imp) <= cap else rng.choice(imp, cap, replace=False)

    def auc(g, i):
        r = rankdata(np.r_[g, i])
        return float((r[:len(g)].sum() - len(g) * (len(g) + 1) / 2) / (len(g) * len(i)))

    full = auc(gen if len(gen) <= 400_000 else g0, imp if len(imp) <= 400_000 else i0)
    boots = [auc(rng.choice(g0, len(g0)), rng.choice(i0, len(i0))) for _ in range(n_boot)]
    return full, float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))


def frozen_path(cfg):
    return Path(cfg.work_dir) / "frozen_thresholds.json"


def calibrate(cfg, name):
    """Uses ONLY calibration identities. Writes the frozen operating point (write-once)."""
    V = load_valid(cfg, name)
    sp = split_identities(V, cfg)
    if len(sp["cal"]) < 2 or len(sp["test"]) < 2:
        _log(f"[{name}] too few eligible identities ({len(sp['cal'])}/{len(sp['test'])}) - skipped")
        return None
    (ga, gb), (ia, ib) = make_pairs(V["codes"], sp["cal"], cfg, cfg.seed + 10)
    gen, imp = score_pairs(V, ga, gb), score_pairs(V, ia, ib)
    thr_far, resolvable = threshold_for_far(imp, cfg.target_far)
    eer_cal, thr_eer = eer_and_threshold(gen, imp)
    entry = {
        "threshold_far": thr_far, "target_far": cfg.target_far, "far_resolvable_on_calibration": resolvable,
        "threshold_eer": thr_eer, "eer_calibration": eer_cal,
        "n_cal_identities": int(len(sp["cal"])), "n_cal_genuine": int(len(gen)), "n_cal_impostor": int(len(imp)),
        "cal_identities_sha256": sha256_text(V["names"][sp["cal"]]),
        "test_identities_sha256": sha256_text(V["names"][sp["test"]]),
        "threshold_source": "CALIBRATION_ONLY", "created_utc": utc_now(), "seed": cfg.seed,
    }
    fp = frozen_path(cfg)
    doc = json.loads(fp.read_text()) if fp.exists() else {"protocol": PROTOCOL_VERSION, "datasets": {}}
    old = doc["datasets"].get(name)
    if old and not cfg.overwrite_frozen:
        same = all(old[k] == entry[k] for k in ("cal_identities_sha256", "test_identities_sha256", "target_far"))
        if not same or abs(old["threshold_far"] - thr_far) > 1e-6:
            raise RuntimeError(f"[{name}] frozen threshold exists and the calibration inputs changed. "
                               f"Set overwrite_frozen=True only if you accept re-freezing BEFORE touching the test set.")
        _log(f"[{name}] frozen threshold already set: {old['threshold_far']:.4f}")
        return old
    doc["datasets"][name] = entry
    fp.write_text(json.dumps(doc, indent=2))
    _log(f"[{name}] frozen threshold (FAR<={cfg.target_far:g} on calibration) = {thr_far:.4f}; "
         f"calibration EER={eer_cal:.4%}{'' if resolvable else '  [WARNING: too few impostors to resolve target FAR]'}")
    return entry


def evaluate_test(cfg, name):
    """Reads the frozen threshold, never re-fits it. Every access is logged for the audit."""
    doc = json.loads(frozen_path(cfg).read_text())
    fz = doc["datasets"].get(name)
    if fz is None:
        return None
    assert fz["threshold_source"] == "CALIBRATION_ONLY"
    V = load_valid(cfg, name)
    sp = split_identities(V, cfg)
    assert sha256_text(V["names"][sp["test"]]) == fz["test_identities_sha256"], "test split changed since freezing"
    assert sha256_text(V["names"][sp["cal"]]) == fz["cal_identities_sha256"], "calibration split changed since freezing"
    (ga, gb), (ia, ib) = make_pairs(V["codes"], sp["test"], cfg, cfg.seed + 20)
    gen, imp = score_pairs(V, ga, gb), score_pairs(V, ia, ib)
    thr = fz["threshold_far"]
    fn, fp_ = int((gen < thr).sum()), int((imp >= thr).sum())
    frr_ci, far_ci = clopper_pearson(fn, len(gen)), clopper_pearson(fp_, len(imp))
    eer, _ = eer_and_threshold(gen, imp)
    auc, a_lo, a_hi = auc_ci(gen, imp, cfg.n_boot, cfg.seed)
    tar_at = {}
    for far in (1e-2, 1e-3, 1e-4, 1e-5):
        if far * len(imp) >= 10:
            t, _ = threshold_for_far(imp, far)
            tar_at[f"{far:g}"] = float((gen >= t).mean())
    thr_eer = fz["threshold_eer"]
    res = {
        "dataset": name, "threshold": thr, "n_test_identities": int(len(sp["test"])),
        "n_genuine": int(len(gen)), "n_impostor": int(len(imp)),
        "FRR": fn / len(gen), "FRR_CI95": frr_ci, "FAR": fp_ / len(imp), "FAR_CI95": far_ci,
        "false_rejects": fn, "false_accepts": fp_,
        "balanced_accuracy": 1 - 0.5 * (fn / len(gen) + fp_ / len(imp)),
        "AUC": auc, "AUC_CI95": [a_lo, a_hi], "EER_test": eer,
        "TAR_at_FAR_test_derived": tar_at,
        "at_EER_threshold": {"FRR": float((gen < thr_eer).mean()), "FAR": float((imp >= thr_eer).mean())},
        "genuine_mean": float(gen.mean()), "impostor_mean": float(imp.mean()),
        "evaluated_utc": utc_now(),
    }
    out = Path(cfg.work_dir) / "results"; out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}_verification.json").write_text(json.dumps(res, indent=2))
    np.savez_compressed(out / f"{name}_test_scores.npz", genuine=gen, impostor=imp, threshold=thr)
    with open(Path(cfg.work_dir) / "test_access_log.jsonl", "a") as f:
        f.write(json.dumps({"dataset": name, "utc": utc_now(), "frozen_threshold": thr}) + "\n")
    _log(f"[{name}] TEST  AUC={auc:.5f}  FAR={fp_/len(imp):.4%} [{far_ci[0]:.4%}, {far_ci[1]:.4%}]  FRR={fn/len(gen):.4%} [{frr_ci[0]:.4%}, {frr_ci[1]:.4%}]  "
         f"(thr={thr:.4f}, {len(gen):,} genuine / {len(imp):,} impostor)")
    return res


# %%
# ============================================================
# 5. IDENTIFICATION (1:N, closed + open set) - chunked, safe for very large galleries
# ============================================================
def build_gallery(V, sp, cfg):
    """One enrolment image per enrolled identity (seeded); the rest are probes."""
    rng = np.random.default_rng(cfg.seed + 30)
    groups, _ = _groups(V["codes"], sp["enrolled"])
    gal, probe = [], []
    for g in groups:
        k = rng.permutation(len(g))
        gal.append(g[k[: cfg.vault_templates_per_identity]])
        probe.append(g[k[cfg.vault_templates_per_identity:]])
    gal_pos = np.concatenate(gal)
    gal_ident = V["codes"][gal_pos]
    probe_pos = np.concatenate(probe) if probe else np.empty(0, dtype=np.int64)
    ugroups, _ = _groups(V["codes"], sp["unknown"]) if len(sp["unknown"]) else ([], None)
    unk_pos = np.concatenate(ugroups) if ugroups else np.empty(0, dtype=np.int64)
    if len(unk_pos) > 20000:
        unk_pos = np.sort(rng.choice(unk_pos, 20000, replace=False))
    return gal_pos, gal_ident, probe_pos, unk_pos


def identify_scores(V, gal_pos, gal_ident, probe_pos, ks=(1, 5, 10)):
    G = get_emb(V, gal_pos)
    step = max(64, int(2e7 // max(1, len(G))))
    ranks = np.empty(len(probe_pos), dtype=np.int64); top1 = np.empty(len(probe_pos), dtype=np.float32)
    top1_id = np.empty(len(probe_pos), dtype=np.int64)
    for s in range(0, len(probe_pos), step):
        P = get_emb(V, probe_pos[s:s + step])
        S = P @ G.T
        true = V["codes"][probe_pos[s:s + step]]
        match = (gal_ident[None, :] == true[:, None])
        best_true = np.where(match, S, -np.inf).max(1)
        ranks[s:s + step] = 1 + (S > best_true[:, None]).sum(1)
        j = S.argmax(1); top1[s:s + step] = S[np.arange(len(S)), j]; top1_id[s:s + step] = gal_ident[j]
    return ranks, top1, top1_id


def evaluate_identification(cfg, name):
    doc = json.loads(frozen_path(cfg).read_text())
    fz = doc["datasets"].get(name)
    if fz is None:
        return None
    V = load_valid(cfg, name); sp = split_identities(V, cfg)
    gal_pos, gal_ident, probe_pos, unk_pos = build_gallery(V, sp, cfg)
    if len(probe_pos) == 0:
        return None
    thr = fz["threshold_far"]
    ranks, top1, top1_id = identify_scores(V, gal_pos, gal_ident, probe_pos)
    correct = ranks == 1
    res = {"dataset": name, "gallery_identities": int(len(sp["enrolled"])), "gallery_templates": int(len(gal_pos)),
           "probes_known": int(len(probe_pos)), "probes_unknown": int(len(unk_pos)),
           "rank1": float(correct.mean()), "rank5": float((ranks <= 5).mean()), "rank10": float((ranks <= 10).mean()),
           "threshold": thr, "DIR_at_threshold": float((correct & (top1 >= thr)).mean())}
    res["rank1_CI95"] = clopper_pearson(int(correct.sum()), len(correct))
    if len(unk_pos):
        _, t_unk, _ = identify_scores(V, gal_pos, gal_ident, unk_pos)
        res["FPIR_at_threshold"] = float((t_unk >= thr).mean())
    out = Path(cfg.work_dir) / "results"; out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}_identification.json").write_text(json.dumps(res, indent=2))
    _log(f"[{name}] IDENT rank-1={res['rank1']:.4%} rank-5={res['rank5']:.4%} DIR@thr={res['DIR_at_threshold']:.4%} "
         f"FPIR={res.get('FPIR_at_threshold', float('nan')):.4%}  (gallery {len(sp['enrolled'])} ids)")
    return res


# %%
# ============================================================
# 6. POST-QUANTUM TEMPLATE VAULT  (ML-KEM-768 + HKDF-SHA256 + AES-256-GCM, SQLite)
# ============================================================
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

try:
    from pqcrypto.kem import ml_kem_768
except Exception as _e:                                       # pragma: no cover
    ml_kem_768 = None
    _PQ_ERR = _e

HKDF_INFO = b"SentinelDNA/ML-KEM-768/AES-256-GCM/v2"
SCRYPT_N, SCRYPT_R, SCRYPT_P = 2 ** 15, 8, 1


class VaultError(Exception):
    pass


class PQVault:
    """Sealed (KEM-wrapped, AEAD-encrypted) templates/images. The ML-KEM secret key is itself wrapped
    under a passphrase-derived key (scrypt + AES-GCM) and only held in memory while unlocked."""

    def __init__(self, directory):
        if ml_kem_768 is None:
            raise VaultError(f"pqcrypto not available: {_PQ_ERR}")
        self.dir = Path(directory); self.dir.mkdir(parents=True, exist_ok=True)
        self.keyfile = self.dir / "keys.json"
        self.db = sqlite3.connect(self.dir / "vault.db")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS sealed(
            record_id TEXT NOT NULL, kind TEXT NOT NULL, identity TEXT NOT NULL, dataset TEXT NOT NULL,
            kem_ct BLOB NOT NULL, salt BLOB NOT NULL, nonce BLOB NOT NULL, ct BLOB NOT NULL,
            PRIMARY KEY(record_id, kind))""")
        self.db.execute("CREATE INDEX IF NOT EXISTS ix_identity ON sealed(identity, kind)")
        self.db.commit()
        self._sk = None
        self.pk = None
        if self.keyfile.exists():
            self.pk = base64.b64decode(json.loads(self.keyfile.read_text())["public_key_b64"])

    # ---- key management ----
    @staticmethod
    def _wrap_key(passphrase, salt):
        return Scrypt(salt=salt, length=32, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P).derive(passphrase.encode())

    def initialize(self, passphrase):
        if self.keyfile.exists():
            raise VaultError("vault already initialised")
        pk, sk = ml_kem_768.keygen()
        salt, nonce = os.urandom(16), os.urandom(12)
        wrapped = AESGCM(self._wrap_key(passphrase, salt)).encrypt(nonce, sk, b"sk-wrap-v2")
        self.keyfile.write_text(json.dumps({
            "version": 2, "kem": "ML-KEM-768", "public_key_b64": base64.b64encode(pk).decode(),
            "wrapped_sk": {"salt_b64": base64.b64encode(salt).decode(), "nonce_b64": base64.b64encode(nonce).decode(),
                           "ct_b64": base64.b64encode(wrapped).decode(),
                           "kdf": {"name": "scrypt", "n": SCRYPT_N, "r": SCRYPT_R, "p": SCRYPT_P}}}, indent=2))
        self.pk = pk
        self._sk = sk

    def unlock(self, passphrase):
        w = json.loads(self.keyfile.read_text())["wrapped_sk"]
        key = self._wrap_key(passphrase, base64.b64decode(w["salt_b64"]))
        try:
            self._sk = AESGCM(key).decrypt(base64.b64decode(w["nonce_b64"]), base64.b64decode(w["ct_b64"]), b"sk-wrap-v2")
        except InvalidTag:
            raise VaultError("wrong passphrase or corrupted key file")

    def lock(self):
        self._sk = None

    # ---- seal / open ----
    @staticmethod
    def _aad(record_id, kind, identity, dataset):
        return json.dumps({"proto": PROTOCOL_VERSION, "record_id": record_id, "kind": kind,
                           "identity": identity, "dataset": dataset}, sort_keys=True, separators=(",", ":")).encode()

    def _seal(self, payload, aad):
        kem_ct, ss = ml_kem_768.encaps(self.pk)               # fresh encapsulation per record
        salt, nonce = os.urandom(16), os.urandom(12)
        key = HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=HKDF_INFO).derive(ss)
        return kem_ct, salt, nonce, AESGCM(key).encrypt(nonce, payload, aad)

    def _open(self, kem_ct, salt, nonce, ct, aad):
        if self._sk is None:
            raise VaultError("vault is locked")
        ss = ml_kem_768.decaps(self._sk, kem_ct)
        key = HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=HKDF_INFO).derive(ss)
        return AESGCM(key).decrypt(nonce, ct, aad)            # raises InvalidTag on ANY tampering

    def add(self, record_id, kind, identity, dataset, payload):
        self.add_many([(record_id, kind, identity, dataset, payload)])

    def add_many(self, items, batch=1000):
        rows = []
        for record_id, kind, identity, dataset, payload in items:
            kem_ct, salt, nonce, ct = self._seal(payload, self._aad(record_id, kind, identity, dataset))
            rows.append((record_id, kind, identity, dataset, kem_ct, salt, nonce, ct))
            if len(rows) >= batch:
                self._flush(rows); rows = []
        if rows:
            self._flush(rows)

    def _flush(self, rows):
        self.db.executemany("INSERT OR REPLACE INTO sealed VALUES (?,?,?,?,?,?,?,?)", rows)
        self.db.commit()

    def count(self, kind="template"):
        return self.db.execute("SELECT COUNT(*) FROM sealed WHERE kind=?", (kind,)).fetchone()[0]

    def get(self, record_id, kind="template"):
        r = self.db.execute("SELECT identity,dataset,kem_ct,salt,nonce,ct FROM sealed WHERE record_id=? AND kind=?",
                            (record_id, kind)).fetchone()
        if r is None:
            raise KeyError(record_id)
        return self._open(r[2], r[3], r[4], r[5], self._aad(record_id, kind, r[0], r[1]))

    # ---- biometric operations (templates only exist in plaintext inside this process) ----
    def templates_of(self, identity):
        out = []
        for rid, ds, kc, sa, no, ct in self.db.execute(
                "SELECT record_id,dataset,kem_ct,salt,nonce,ct FROM sealed WHERE identity=? AND kind='template'", (identity,)):
            out.append(np.frombuffer(self._open(kc, sa, no, ct, self._aad(rid, "template", identity, ds)), dtype=np.float32))
        return np.stack(out) if out else np.empty((0, EMB_DIM), np.float32)

    def verify(self, identity, probe, threshold):
        T = self.templates_of(identity)
        if len(T) == 0:
            return False, float("-inf")
        s = float((T @ probe).max())
        return s >= threshold, s

    def load_index(self, batch=5000):
        """Decrypt every template ONCE into an in-memory matrix for fast 1:N search on large galleries.
        The plaintext matrix lives only in this process; drop it (del / lock) when done."""
        ids, mats = [], []
        cur = self.db.execute("SELECT record_id,identity,dataset,kem_ct,salt,nonce,ct FROM sealed WHERE kind='template'")
        while True:
            rows = cur.fetchmany(batch)
            if not rows:
                break
            mats.append(np.stack([np.frombuffer(self._open(kc, sa, no, ct, self._aad(rid, "template", idn, ds)), dtype=np.float32)
                                  for rid, idn, ds, kc, sa, no, ct in rows]))
            ids.extend(r[1] for r in rows)
        return np.asarray(ids, dtype=object), (np.concatenate(mats) if mats else np.empty((0, EMB_DIM), np.float32))

    @staticmethod
    def match_index(index, probe, threshold):
        ids, M = index
        s = M @ probe
        k = int(s.argmax())
        return (ids[k] if s[k] >= threshold else None), ids[k], float(s[k])

    def identify(self, probe, threshold, batch=2000):
        best, best_id = -np.inf, None
        cur = self.db.execute("SELECT record_id,identity,dataset,kem_ct,salt,nonce,ct FROM sealed WHERE kind='template'")
        while True:
            rows = cur.fetchmany(batch)
            if not rows:
                break
            M = np.stack([np.frombuffer(self._open(kc, sa, no, ct, self._aad(rid, "template", idn, ds)), dtype=np.float32)
                          for rid, idn, ds, kc, sa, no, ct in rows])
            s = M @ probe
            k = int(s.argmax())
            if s[k] > best:
                best, best_id = float(s[k]), rows[k][1]
        return (best_id if best >= threshold else None), best_id, best


def get_passphrase(cfg):
    p = os.environ.get(cfg.vault_passphrase_env)
    if p:
        return p
    try:
        if sys.stdin and sys.stdin.isatty() or "google.colab" in sys.modules:
            return getpass.getpass("Vault passphrase (new or existing): ")
    except Exception:
        pass
    p = secrets.token_urlsafe(24)                         # unattended run (e.g. Kaggle "Save & Run All")
    os.environ[cfg.vault_passphrase_env] = p
    _log(f"WARNING: no passphrase available -> generated a random one for this run: {p}")
    return p


def vault_demo(cfg, name):
    """Enrol the gallery into the PQ vault, then verify/identify probes THROUGH the vault and check that the
    decisions are identical to the plaintext evaluation."""
    fz = json.loads(frozen_path(cfg).read_text())["datasets"].get(name)
    if fz is None:
        return None
    V = load_valid(cfg, name); sp = split_identities(V, cfg)
    gal_pos, gal_ident, probe_pos, unk_pos = build_gallery(V, sp, cfg)
    if len(probe_pos) == 0:
        return None
    thr = fz["threshold_far"]
    vdir = Path(cfg.work_dir) / "vault" / re.sub(r"[^A-Za-z0-9_.-]+", "_", name)
    vault = PQVault(vdir)
    pw = get_passphrase(cfg)
    if not vault.keyfile.exists():
        vault.initialize(pw)
    else:
        vault.unlock(pw)
    G = get_emb(V, gal_pos)
    names = V["names"]
    man = V["manifest"]
    t0 = time.perf_counter()
    items = []
    for k, (pos, ident) in enumerate(zip(gal_pos, gal_ident)):
        rid = f"{name}:{int(V['uid'][pos])}"
        items.append((rid, "template", str(names[ident]), name, G[k].astype(np.float32).tobytes()))
    vault.add_many(items)
    if cfg.vault_store_images:
        root = dataset_root(cfg, name)
        vault.add_many((f"{name}:{int(V['uid'][pos])}", "image", str(names[ident]), name,
                        (root / man.relpath[int(V['uid'][pos])]).read_bytes()) for pos, ident in zip(gal_pos, gal_ident))
    t_enroll = (time.perf_counter() - t0) * 1000 / max(1, len(items))

    rng = np.random.default_rng(cfg.seed + 40)
    n = min(cfg.vault_demo_probes, len(probe_pos))
    sel = rng.choice(len(probe_pos), n, replace=False)
    P = get_emb(V, probe_pos[sel]); true_ident = V["codes"][probe_pos[sel]]
    ok_verify = ok_ident = 0; t_ver = t_idn = 0.0
    gid_to_name = {int(c): str(names[c]) for c in np.unique(gal_ident)}
    for p, ti in zip(P, true_ident):
        # genuine claim + impostor claim (random other enrolled identity)
        other = int(rng.choice([c for c in gid_to_name if c != int(ti)])) if len(gid_to_name) > 1 else int(ti)
        for claim, expect_true in ((int(ti), True), (other, False)):
            claim_name = gid_to_name.get(claim)
            if claim_name is None:
                continue
            t = time.perf_counter(); acc, sc = vault.verify(claim_name, p, thr); t_ver += time.perf_counter() - t
            plain = bool((G[gal_ident == claim] @ p).max() >= thr)
            ok_verify += int(acc == plain)
    n_id = min(100, n)
    for p in P[:n_id]:
        t = time.perf_counter(); acc_id, top_id, sc = vault.identify(p, thr); t_idn += time.perf_counter() - t
        plain_top = gal_ident[int((G @ p).argmax())]
        ok_ident += int(top_id == gid_to_name[int(plain_top)])
    t = time.perf_counter(); index = vault.load_index(); t_index = time.perf_counter() - t
    t = time.perf_counter(); ok_idx = 0
    for p in P:
        _, top_id, _ = PQVault.match_index(index, p, thr)
        ok_idx += int(top_id == gid_to_name[int(gal_ident[int((G @ p).argmax())])])
    t_idx_probe = (time.perf_counter() - t) * 1000 / max(1, len(P)); del index
    res = {"dataset": name, "templates_sealed": vault.count(), "enroll_ms_per_template": t_enroll,
           "index_decrypt_all_s": t_index, "identify_ms_per_probe_indexed": t_idx_probe,
           "decision_equivalence_indexed": ok_idx / max(1, len(P)),
           "verify_ms_per_claim": 1000 * t_ver / max(1, 2 * n),
           "identify_ms_per_probe": 1000 * t_idn / max(1, n_id),
           "decision_equivalence_verify": ok_verify / max(1, 2 * n), "decision_equivalence_identify": ok_ident / max(1, n_id),
           "gallery_size": int(len(gal_pos))}
    (Path(cfg.work_dir) / "results").mkdir(parents=True, exist_ok=True)
    (Path(cfg.work_dir) / "results" / f"{name}_vault.json").write_text(json.dumps(res, indent=2))
    vault.lock()
    _log(f"[{name}] VAULT sealed={res['templates_sealed']} enroll={t_enroll:.2f} ms  verify={res['verify_ms_per_claim']:.2f} ms  "
         f"identify={res['identify_ms_per_probe']:.1f} ms (indexed: {t_idx_probe:.2f} ms after {t_index:.1f}s decrypt-once)  decision-equivalence={res['decision_equivalence_verify']:.4f}/"
         f"{res['decision_equivalence_identify']:.4f}")
    return res


# %%
# ============================================================
# 7. AUDIT (integrity, leakage, crypto negative tests, provenance)
# ============================================================
def audit_crypto(cfg):
    """Negative tests: every kind of tampering must be rejected; round trips must be exact."""
    import tempfile
    results = {}
    with tempfile.TemporaryDirectory() as td:
        v = PQVault(td); v.initialize("correct horse battery staple")
        rng = np.random.default_rng(0)
        T = rng.standard_normal((20, EMB_DIM)).astype(np.float32)
        v.add_many((f"r{i}", "template", f"id{i%5}", "audit", T[i].tobytes()) for i in range(20))
        results["roundtrip_exact"] = all(np.array_equal(np.frombuffer(v.get(f"r{i}"), np.float32), T[i]) for i in range(20))

        def rejected(sql, args=()):
            v.db.execute(sql, args); v.db.commit()
            try:
                v.get("r3"); return False
            except InvalidTag:
                return True
            finally:
                v.add("r3", "template", "id3", "audit", T[3].tobytes())      # restore

        row = v.db.execute("SELECT kem_ct,ct FROM sealed WHERE record_id='r3'").fetchone()
        flip = lambda b: bytes([b[0] ^ 1]) + b[1:]
        results["reject_ciphertext_bitflip"] = rejected("UPDATE sealed SET ct=? WHERE record_id='r3'", (flip(row[1]),))
        results["reject_kem_ciphertext_bitflip"] = rejected("UPDATE sealed SET kem_ct=? WHERE record_id='r3'", (flip(row[0]),))
        results["reject_identity_swap"] = rejected("UPDATE sealed SET identity='id0' WHERE record_id='r3'")
        results["reject_dataset_swap"] = rejected("UPDATE sealed SET dataset='other' WHERE record_id='r3'")
        # replay: copy r3's ciphertext under another record id
        r3 = v.db.execute("SELECT identity,dataset,kem_ct,salt,nonce,ct FROM sealed WHERE record_id='r3'").fetchone()
        v.db.execute("INSERT OR REPLACE INTO sealed VALUES ('r_replay','template',?,?,?,?,?,?)", r3); v.db.commit()
        try:
            v.get("r_replay"); results["reject_replay_under_other_id"] = False
        except InvalidTag:
            results["reject_replay_under_other_id"] = True
        v.lock()
        try:
            v.get("r0"); results["locked_vault_refuses"] = False
        except VaultError:
            results["locked_vault_refuses"] = True
        try:
            v.unlock("wrong passphrase"); results["wrong_passphrase_refused"] = False
        except VaultError:
            results["wrong_passphrase_refused"] = True
        v.unlock("correct horse battery staple")
        results["sizes_bytes"] = {"ml_kem_768_ciphertext": len(row[0]), "sealed_template": len(row[1])}
        v.db.close()
    results["all_passed"] = all(v for k, v in results.items() if isinstance(v, bool))
    return results


def audit_all(cfg):
    out = Path(cfg.work_dir) / "results"; out.mkdir(parents=True, exist_ok=True)
    report = {"protocol": PROTOCOL_VERSION, "generated_utc": utc_now(), "findings": [], "datasets": {}}
    def finding(level, msg):
        report["findings"].append({"level": level, "message": msg}); _log(f"AUDIT {level}: {msg}")
    try:
        import insightface, onnxruntime, cryptography, pqcrypto
        ver = {"insightface": insightface.__version__, "onnxruntime": onnxruntime.__version__,
               "cryptography": cryptography.__version__, "pqcrypto": getattr(pqcrypto, "__version__", "n/a")}
    except Exception:
        ver = {}
    report["environment"] = {"python": sys.version.split()[0], "platform": platform.platform(),
                             "cpu_count": os.cpu_count(), "device_resolved": resolve_device(cfg.device, quiet=True), "versions": ver, "config": asdict(cfg)}
    fz = json.loads(frozen_path(cfg).read_text()) if frozen_path(cfg).exists() else {"datasets": {}}
    report["frozen_thresholds_sha256"] = sha256_file(frozen_path(cfg)) if frozen_path(cfg).exists() else None
    log = Path(cfg.work_dir) / "test_access_log.jsonl"
    accesses = [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
    for name in cfg.datasets:
        d = ds_dir(cfg, name); info = {}
        if not (d / "status.npy").exists():
            finding("WARN", f"[{name}] no embeddings found"); continue
        V = load_valid(cfg, name)
        st = V["status"]; n = len(st)
        counts = {ST_NAMES[i]: int((st == i).sum()) for i in range(5)}
        fail = 1 - counts["OK"] / n
        info.update(images=n, status_counts=counts, failure_rate=fail,
                    identities=int(len(V["names"])), manifest_sha256=sha256_file(d / "manifest.csv.gz"))
        if counts["PENDING"]:
            finding("ERROR", f"[{name}] {counts['PENDING']} images never processed (rerun the embed stage)")
        if fail > 0.05:
            finding("WARN", f"[{name}] {fail:.1%} of images produced no embedding - report this exclusion rate in the paper")
        E = np.asarray(V["E"][V["uid"][: min(len(V['uid']), 50_000)]], dtype=np.float32)
        norms = np.linalg.norm(E, axis=1)
        info["embedding_norm_min_max"] = [float(norms.min()), float(norms.max())]
        if not np.all(np.isfinite(E)) or abs(norms.mean() - 1) > 1e-3:
            finding("ERROR", f"[{name}] embeddings are not finite / unit-norm")
        sp = split_identities(V, cfg)
        info["identity_split"] = {k: int(len(v)) for k, v in sp.items()}
        if set(sp["cal"]) & set(sp["test"]):
            finding("ERROR", f"[{name}] calibration and test identities overlap")
        z = fz["datasets"].get(name)
        if z:
            if z.get("threshold_source") != "CALIBRATION_ONLY":
                finding("ERROR", f"[{name}] threshold provenance is not CALIBRATION_ONLY")
            if z["test_identities_sha256"] != sha256_text(V["names"][sp["test"]]):
                finding("ERROR", f"[{name}] test identity set differs from the one frozen with the threshold")
            if not z["far_resolvable_on_calibration"]:
                finding("WARN", f"[{name}] too few calibration impostor pairs to resolve FAR={z['target_far']:g}; "
                                f"the FAR target is not statistically supported on this dataset")
        k = sum(1 for a in accesses if a["dataset"] == name)
        info["test_set_evaluations"] = k
        if k > 1:
            finding("WARN", f"[{name}] test set evaluated {k} times (all with the same frozen threshold - see test_access_log.jsonl)")
        # near-duplicate / label-noise probe across identities (sample)
        m = min(3000, len(V["uid"])); rng = np.random.default_rng(cfg.seed)
        sel = np.sort(rng.choice(len(V["uid"]), m, replace=False)); Es = get_emb(V, sel); S = Es @ Es.T
        iu = np.triu_indices(m, 1); diff = V["codes"][sel][iu[0]] != V["codes"][sel][iu[1]]
        dup = int(((S[iu] > 0.9) & diff).sum())
        info["cross_identity_pairs_cos_gt_0.9_in_sample"] = dup
        if dup:
            finding("WARN", f"[{name}] {dup} cross-identity pairs with cosine > 0.9 in a {m}-image sample "
                            f"(possible duplicate identities / label noise)")
        report["datasets"][name] = info
    c = audit_crypto(cfg); report["crypto_negative_tests"] = c
    finding("OK" if c["all_passed"] else "ERROR", f"crypto negative tests: {'all passed' if c['all_passed'] else c}")
    for name in cfg.datasets:
        vj = out / f"{name}_vault.json"
        if vj.exists():
            v = json.loads(vj.read_text())
            if min(v["decision_equivalence_verify"], v["decision_equivalence_identify"], v.get("decision_equivalence_indexed", 1.0)) < 1.0:
                finding("ERROR", f"[{name}] vault decisions differ from plaintext decisions")
    report["n_errors"] = sum(f["level"] == "ERROR" for f in report["findings"])
    (out / "audit_report.json").write_text(json.dumps(report, indent=2, default=str))
    _log(f"AUDIT complete: {report['n_errors']} error(s), {sum(f['level']=='WARN' for f in report['findings'])} warning(s) -> {out/'audit_report.json'}")
    return report


# %%
# ============================================================
# 8. REPORTING (tables + figures)
# ============================================================
def summarize(cfg):
    out = Path(cfg.work_dir) / "results"; out.mkdir(parents=True, exist_ok=True); rows = []
    for name in cfg.datasets:
        r = {}
        for part in ("verification", "identification", "vault"):
            p = out / f"{name}_{part}.json"
            if p.exists():
                r[part] = json.loads(p.read_text())
        if "verification" not in r:
            continue
        v, i, q = r["verification"], r.get("identification", {}), r.get("vault", {})
        d = ds_dir(cfg, name); st = np.asarray(np.load(d / "status.npy", mmap_mode="r"))
        rows.append({
            "Dataset": name.upper(), "Images": len(st), "Usable %": round(100 * (st == ST_OK).mean(), 2),
            "Test identities": v["n_test_identities"], "Genuine pairs": v["n_genuine"], "Impostor pairs": v["n_impostor"],
            "Frozen thr": round(v["threshold"], 4),
            "AUC": f"{v['AUC']:.5f} [{v['AUC_CI95'][0]:.5f}, {v['AUC_CI95'][1]:.5f}]",
            "FAR %": f"{100*v['FAR']:.4f} [{100*v['FAR_CI95'][0]:.4f}, {100*v['FAR_CI95'][1]:.4f}]",
            "FRR %": f"{100*v['FRR']:.4f} [{100*v['FRR_CI95'][0]:.4f}, {100*v['FRR_CI95'][1]:.4f}]",
            "EER % (test)": round(100 * v["EER_test"], 4),
            "Rank-1 %": round(100 * i.get("rank1", float("nan")), 3),
            "DIR@thr %": round(100 * i.get("DIR_at_threshold", float("nan")), 3),
            "FPIR %": round(100 * i.get("FPIR_at_threshold", float("nan")), 3),
            "Vault verify ms": round(q.get("verify_ms_per_claim", float("nan")), 3),
            "Vault enroll ms": round(q.get("enroll_ms_per_template", float("nan")), 3),
        })
    df = pd.DataFrame(rows)
    if df.empty:
        _log("summary: no dataset finished the verification stage")
        return df
    df.to_csv(out / "summary.csv", index=False)
    try:
        (out / "summary.md").write_text(df.to_markdown(index=False))
    except Exception:
        pass
    return df


def plot_results(cfg):
    import matplotlib
    import matplotlib.pyplot as plt
    out = Path(cfg.work_dir) / "results"
    names = [n for n in cfg.datasets if (out / f"{n}_test_scores.npz").exists()]
    if not names:
        return
    fig, ax = plt.subplots(len(names), 3, figsize=(16, 4.2 * len(names)), squeeze=False)
    for r, n in enumerate(names):
        z = np.load(out / f"{n}_test_scores.npz"); g, im, thr = z["genuine"], z["impostor"], float(z["threshold"])
        ax[r, 0].hist(im, bins=100, alpha=.6, density=True, label="impostor"); ax[r, 0].hist(g, bins=100, alpha=.6, density=True, label="genuine")
        ax[r, 0].axvline(thr, color="k", ls="--", label=f"frozen thr {thr:.3f}"); ax[r, 0].set_title(f"{n.upper()} test scores"); ax[r, 0].legend()
        far = np.logspace(-5, 0, 200); si = np.sort(im)
        tar = [(g >= si[min(len(si) - 1, max(0, int(np.ceil(len(si) * (1 - f))) - 1))]).mean() for f in far]
        ax[r, 1].semilogx(far, tar); ax[r, 1].set_xlabel("FAR"); ax[r, 1].set_ylabel("TAR"); ax[r, 1].set_title("ROC (test)"); ax[r, 1].grid(alpha=.3)
        ax[r, 1].set_xlim(1e-5, 1); ax[r, 1].set_ylim(max(0, min(tar) - .01), 1.002)
        ip = out / f"{n}_identification.json"
        if ip.exists():
            j = json.loads(ip.read_text()); ax[r, 2].bar(["rank-1", "rank-5", "rank-10"], [j["rank1"], j["rank5"], j["rank10"]])
            ax[r, 2].set_ylim(max(0, j["rank1"] - .1), 1.0); ax[r, 2].set_title(f"{n.upper()} identification (gallery {j['gallery_identities']} ids)")
    plt.tight_layout(); plt.savefig(out / "results.png", dpi=170)
    try:
        plt.show()
    except Exception:
        pass


# %%
# ============================================================
# 9. MODEL BUNDLE: export the finished model + frozen operating points, and a runtime to use it
# ============================================================
MODEL_FILES = ("det_10g.onnx", "w600k_r50.onnx")          # buffalo_l: SCRFD detector + ArcFace-R50 (512-d)


def export_model_bundle(cfg, out_dir=None):
    """Dump everything needed to run the trained pipeline elsewhere (no data, no embeddings, no private keys):
    ONNX weights, frozen thresholds with provenance and test metrics, preprocessing, runtime code, checksums, zip."""
    work = Path(cfg.work_dir)
    if not frozen_path(cfg).exists():
        raise RuntimeError("No frozen thresholds found - run the calibrate stage before exporting.")
    fz = json.loads(frozen_path(cfg).read_text())
    out = Path(out_dir) if out_dir else work / "model_bundle"
    if out.exists():
        shutil.rmtree(out)
    mdir = out / "insightface" / "models" / "buffalo_l"
    mdir.mkdir(parents=True)
    models = None
    if cfg.embedder == "insightface":
        src = Path(cfg.model_root) / "models" / "buffalo_l"
        for f in MODEL_FILES:
            if not (src / f).exists():
                raise FileNotFoundError(f"{src / f} missing - run the embed stage first")
            shutil.copy2(src / f, mdir / f)
        models = {f: sha256_file(mdir / f) for f in MODEL_FILES}
    res = work / "results"
    ops = {}
    for name, e in fz["datasets"].items():
        op = {k: e[k] for k in ("threshold_far", "target_far", "threshold_eer", "threshold_source",
                                "far_resolvable_on_calibration", "n_cal_identities", "n_cal_genuine", "n_cal_impostor",
                                "cal_identities_sha256", "test_identities_sha256", "created_utc")}
        for part, keys in (("verification", ("AUC", "AUC_CI95", "FAR", "FAR_CI95", "FRR", "FRR_CI95", "EER_test",
                                              "n_genuine", "n_impostor", "n_test_identities")),
                           ("identification", ("rank1", "rank5", "DIR_at_threshold", "FPIR_at_threshold", "gallery_identities"))):
            f = res / f"{name}_{part}.json"
            if f.exists():
                j = json.loads(f.read_text()); op[part] = {k: j[k] for k in keys if k in j}
        ops[name] = op
    default_ds = max(ops, key=lambda k: ops[k]["n_cal_impostor"])
    try:
        import insightface, onnxruntime
        ver = {"insightface": insightface.__version__, "onnxruntime": onnxruntime.__version__}
    except Exception:
        ver = {}
    card = {
        "protocol": PROTOCOL_VERSION, "created_utc": utc_now(), "base_model": "InsightFace buffalo_l (not retrained)",
        "models": models, "embedding_config": {
            "mode": cfg.mode, "det_size": list(cfg.det_size), "det_thresh": cfg.det_thresh,
            "face_select": cfg.face_select, "min_det_score": cfg.min_det_score, "retry_below": cfg.retry_below,
            "min_side_upscale": cfg.min_side_upscale, "rec_batch": cfg.rec_batch, "embedding_dim": EMB_DIM,
            "alignment": "5-point similarity transform to 112x112 (ArcFace)", "normalisation": "L2", "similarity": "cosine"},
        "decision_rule": "accept if cosine_similarity >= threshold",
        "default_dataset": default_ds, "operating_points": ops,
        "vault": {"kem": "ML-KEM-768", "kdf": "HKDF-SHA256", "aead": "AES-256-GCM", "sk_wrap": "scrypt+AES-256-GCM",
                  "keys_included_in_bundle": False},
        "environment": {"python": sys.version.split()[0], "versions": ver},
        "limitations": [
            "Thresholds are frozen per dataset on its own calibration identities; recalibrate on your target population before deployment.",
            "No liveness / presentation-attack detection.",
            "InsightFace buffalo_l weights are licensed for non-commercial research use only."],
    }
    (out / "model_card.json").write_text(json.dumps(card, indent=2))
    try:
        shutil.copy2(__file__, out / "sentinel_face_identity.py")
    except NameError:
        _log("WARNING: could not locate the module file; copy sentinel_face_identity.py into the bundle manually")
    (out / "README_MODEL.md").write_text(f"""# Sentinel Face Identity model bundle

Base model: InsightFace buffalo_l (SCRFD detector + ArcFace-R50, 512-d). Decision rule: cosine similarity >= frozen threshold.
Default operating point: dataset `{default_ds}` (threshold {ops[default_ds]['threshold_far']:.4f}, target FAR {ops[default_ds]['target_far']:g}).
**Recalibrate on your own population before deployment.** No private keys, passphrases, images or embeddings are in this bundle.

```python
from sentinel_face_identity import FaceIdentityModel, PQVault
m = FaceIdentityModel(".", device="auto")                  # GPU if available, else CPU
print(m.verify_pair("a.jpg", "b.jpg"))                     # {{'accept': ..., 'score': ..., 'threshold': ...}}

vault = PQVault("my_vault"); vault.initialize("choose a strong passphrase")   # new vault (ML-KEM-768)
m.enroll(vault, "alice", "alice_1.jpg")
print(m.verify_claim(vault, "alice", "alice_2.jpg"))
print(m.identify(vault, "unknown.jpg"))
```
Requirements: `pip install insightface onnxruntime-gpu (or onnxruntime) pqcrypto cryptography numpy opencv-python-headless pandas`.
License note: InsightFace pretrained models are for non-commercial research use.
""")
    man = {str(f.relative_to(out)): sha256_file(f) for f in sorted(out.rglob("*")) if f.is_file()}
    (out / "bundle_manifest.json").write_text(json.dumps({"files": man}, indent=2))
    zpath = work / "sentinel_face_identity_model_bundle.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
        for f in sorted(out.rglob("*")):
            if f.is_file():
                z.write(f, Path("sentinel_face_identity_model") / f.relative_to(out))
    _log(f"MODEL BUNDLE written: {out}  ({sum(f.stat().st_size for f in out.rglob('*') if f.is_file())/1e6:.0f} MB)  zip: {zpath}")
    return zpath


class FaceIdentityModel:
    """Runtime for an exported bundle: embed, verify a pair, and enrol/verify/identify through the PQ vault."""

    def __init__(self, bundle_dir=".", device="auto", dataset=None, threshold=None, verify_files=True):
        b = Path(bundle_dir)
        self.card = json.loads((b / "model_card.json").read_text())
        if verify_files:
            man = json.loads((b / "bundle_manifest.json").read_text())["files"]
            for rel, h in man.items():
                if rel.endswith(".onnx") and sha256_file(b / rel) != h:
                    raise RuntimeError(f"checksum mismatch for {rel} - bundle is corrupted or tampered with")
        e = self.card["embedding_config"]
        self.cfg = Config(work_dir=str(b / ".runtime"), model_root=str(b / "insightface"), device=device, mode=e["mode"],
                          det_size=tuple(e["det_size"]), det_thresh=e["det_thresh"],
                          face_select=e.get("face_select", "center"), min_det_score=e.get("min_det_score", 0.0),
                          retry_below=e.get("retry_below", 0.6),
                          min_side_upscale=e["min_side_upscale"], rec_batch=e["rec_batch"], n_workers=1)
        self.embedder = InsightEmbedder(self.cfg, threads=0)
        self.dataset = dataset or self.card["default_dataset"]
        self.threshold = float(threshold if threshold is not None else
                               self.card["operating_points"][self.dataset]["threshold_far"])

    @staticmethod
    def _bgr(x):
        return read_image_bgr(str(x)) if isinstance(x, (str, Path)) else x

    def embed(self, image):
        st, _, emb = self.embedder.embed_batch_bgr([self._bgr(image)])[0]
        return ST_NAMES[st], emb

    def verify_pair(self, a, b):
        (sa, ea), (sb, eb) = self.embed(a), self.embed(b)
        if ea is None or eb is None:
            return {"accept": False, "score": None, "threshold": self.threshold, "status": f"{sa}/{sb}"}
        sc = float(ea @ eb)
        return {"accept": sc >= self.threshold, "score": sc, "threshold": self.threshold, "status": "OK"}

    def enroll(self, vault, identity, image, record_id=None):
        st, e = self.embed(image)
        if e is None:
            return {"enrolled": False, "status": st}
        rid = record_id or f"{identity}:{secrets.token_hex(6)}"
        vault.add(rid, "template", identity, self.dataset, e.astype(np.float32).tobytes())
        return {"enrolled": True, "record_id": rid, "status": "OK"}

    def verify_claim(self, vault, identity, image):
        st, e = self.embed(image)
        if e is None:
            return {"accept": False, "score": None, "status": st}
        acc, sc = vault.verify(identity, e, self.threshold)
        return {"accept": bool(acc), "score": sc, "threshold": self.threshold, "status": "OK"}

    def identify(self, vault_or_index, image):
        """vault_or_index: a PQVault (decrypts per query) or the tuple from vault.load_index() (fast for big galleries)."""
        st, e = self.embed(image)
        if e is None:
            return {"identity": None, "score": None, "status": st}
        if isinstance(vault_or_index, PQVault):
            who, best_id, sc = vault_or_index.identify(e, self.threshold)
        else:
            who, best_id, sc = PQVault.match_index(vault_or_index, e, self.threshold)
        return {"identity": who, "best_candidate": best_id, "score": sc, "threshold": self.threshold, "status": "OK"}


# %%
# ============================================================
# 9b. DIAGNOSTICS: why do some genuine pairs score like impostors?
# ============================================================
def diagnose_genuine_failures(cfg, name, n=12, thumb=170):
    """Lists/plots the lowest-scoring genuine TEST pairs with the detector confidence of both images.
    Wrong face crops (crowd photos, off-centre faces, false detections) show up immediately."""
    import cv2
    fz = json.loads(frozen_path(cfg).read_text())["datasets"][name]
    V = load_valid(cfg, name); sp = split_identities(V, cfg)
    (ga, gb), _ = make_pairs(V["codes"], sp["test"], cfg, cfg.seed + 20)
    gen = score_pairs(V, ga, gb)
    thr = fz["threshold_far"]
    bad = gen < thr
    d = ds_dir(cfg, name)
    det = np.asarray(np.load(d / "score.npy", mmap_mode="r"))
    ua, ub = V["uid"][ga], V["uid"][gb]
    pair_det = np.minimum(det[ua], det[ub])
    allimg = det[V["uid"]]
    print(f"[{name}] genuine pairs below threshold: {bad.mean():.2%} ({int(bad.sum())}/{len(gen)})")
    if bad.any() and (~bad).any():
        print(f"  detector score of the weaker image in a pair: failing pairs median={np.median(pair_det[bad]):.3f}  "
              f"passing pairs median={np.median(pair_det[~bad]):.3f}")
    for t in (0.5, 0.6, 0.7, 0.8):
        sel = pair_det < t
        if sel.sum():
            print(f"  pairs whose weaker image has det score < {t}: {int(sel.sum()):5d}  -> {bad[sel].mean():.1%} of them fail")
    print(f"  images with det score < 0.6: {(allimg < 0.6).mean():.2%}")
    order = np.argsort(gen)[:n]
    root = dataset_root(cfg, name); man = V["manifest"]
    tiles = []
    for k in order:
        row = []
        for u in (ua[k], ub[k]):
            im = read_image_bgr(str(root / man.relpath[int(u)]))
            im = cv2.resize(im, (thumb, thumb)) if im is not None else np.zeros((thumb, thumb, 3), np.uint8)
            cv2.putText(im, f"det {det[int(u)]:.2f}", (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
            row.append(im)
        cv2.putText(row[0], f"cos {gen[k]:.2f}", (4, thumb - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
        tiles.append(np.hstack(row))
    cols = 3
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    grid = np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)])
    out = Path(cfg.work_dir) / "results" / f"{name}_worst_genuine_pairs.png"
    cv2.imwrite(str(out), grid)
    return out


# %%
# ============================================================
# 9c. CANCELLABLE TEMPLATES: salted, key-seeded pseudo-random projection (revocable biometrics)
# ============================================================
class CancellableTransform:
    """protected = normalize(M @ embedding)   with M a random orthogonal (or Gaussian) matrix.

    M is regenerated on demand by a PRNG whose seed is
        HKDF-SHA256(master_key, salt=<public salt>, info="cancellable-rp-v1|<identity>|<version>")
      * salt    - random, stored IN CLEAR next to the protected template; makes every enrolment's matrix unique
      * key     - SECRET (user token / device / server secret); without it M cannot be regenerated
      * version - integer. Revocation = new salt (and version+1) -> re-enrol -> the old template is useless
    PRNG "aesctr": AES-256-CTR keystream -> uniform -> Box-Muller normals (cryptographic-grade stream).
    PRNG "pcg64" : numpy PCG64 (fast, NOT cryptographic - fine for experiments only).
    An orthogonal M preserves cosine similarity exactly, so matching accuracy equals the unprotected system when
    the same (key, salt, version) is used; a different key/salt gives an uncorrelated template (cos ~ N(0, 1/sqrt(d)))."""
    TAG = "cancellable-rp-v1"

    def __init__(self, master_key, dim=512, out_dim=None, kind="orthogonal", prng="aesctr"):
        if isinstance(master_key, str):
            master_key = master_key.encode()
        if kind not in ("orthogonal", "gaussian"):
            raise ValueError("kind must be 'orthogonal' or 'gaussian'")
        if prng not in ("aesctr", "pcg64"):
            raise ValueError("prng must be 'aesctr' or 'pcg64'")
        self.key, self.dim, self.kind, self.prng = bytes(master_key), int(dim), kind, prng
        self.out_dim = int(out_dim or dim)
        if kind == "orthogonal" and self.out_dim > self.dim:
            raise ValueError("orthogonal projection needs out_dim <= dim")

    @staticmethod
    def new_salt():
        return os.urandom(16)

    def seed(self, identity, salt, version=0):
        return HKDF(algorithm=hashes.SHA256(), length=32, salt=bytes(salt),
                    info=f"{self.TAG}|{identity}|{int(version)}".encode()).derive(self.key)

    def _normals(self, seed, n):
        if self.prng == "pcg64":
            return np.random.Generator(np.random.PCG64(int.from_bytes(seed, "big"))).standard_normal(n)
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        m = (n + 1) // 2
        raw = np.frombuffer(Cipher(algorithms.AES(seed), modes.CTR(b"\x00" * 16)).encryptor().update(b"\x00" * (16 * m)),
                            dtype=np.uint64)
        u = ((raw >> np.uint64(11)).astype(np.float64) + 0.5) * (2.0 ** -53)      # uniform in (0,1)
        r, th = np.sqrt(-2.0 * np.log(u[:m])), 2.0 * np.pi * u[m:2 * m]
        return np.concatenate([r * np.cos(th), r * np.sin(th)])[:n]

    def matrix(self, identity, salt, version=0):
        s = self.seed(identity, salt, version)
        if self.kind == "orthogonal":
            Q, R = np.linalg.qr(self._normals(s, self.dim * self.dim).reshape(self.dim, self.dim))
            Q = Q * np.sign(np.diag(R))                                         # Haar-distributed orthogonal matrix
            return np.ascontiguousarray(Q[: self.out_dim]).astype(np.float32)
        return (self._normals(s, self.out_dim * self.dim).reshape(self.out_dim, self.dim) / math.sqrt(self.out_dim)).astype(np.float32)

    @staticmethod
    def apply(M, E):
        Z = np.asarray(E, np.float32) @ M.T
        return Z / (np.linalg.norm(Z, axis=-1, keepdims=True) + 1e-12)

    def protect(self, emb, identity, salt, version=0):
        return self.apply(self.matrix(identity, salt, version), emb)

    # ---- wire format stored in the vault: magic | version | salt | float32 vector ----
    @staticmethod
    def pack(vec, salt, version):
        v = np.asarray(vec, np.float32)
        return b"CT1" + struct.pack("<I", int(version)) + bytes(salt) + struct.pack("<I", len(v)) + v.tobytes()

    @staticmethod
    def unpack(blob):
        if blob[:3] != b"CT1":
            raise ValueError("not a cancellable template")
        version = struct.unpack("<I", blob[3:7])[0]; salt = blob[7:23]
        n = struct.unpack("<I", blob[23:27])[0]
        return np.frombuffer(blob[27:27 + 4 * n], np.float32).copy(), salt, version


def _eval_key(seed):
    return hashlib.sha256(f"sentinel-cancellable-eval-key|{seed}".encode()).digest()


def _salt_fn(seed, version=0):
    return lambda c: hashlib.sha256(f"salt|{seed}|{version}|{int(c)}".encode()).digest()[:16]   # eval only; real systems: os.urandom


def _protected_scores(V, a, b, T, salt_fn, version=0):
    """For every pair (a=gallery/enrolled, b=probe), grouped by the CLAIMED identity (= identity of a):
         s_claim - both vectors projected with the claimed identity's matrix   (genuine use / stolen-token impostor)
         s_wrong - the probe is projected with an independent matrix            (impostor presenting his OWN token)"""
    codes, names = V["codes"], V["names"]
    ca = codes[a]
    out_c = np.empty(len(a), np.float32); out_w = np.empty(len(a), np.float32)
    order = np.argsort(ca, kind="stable")
    for grp in np.split(order, np.flatnonzero(np.diff(ca[order])) + 1):
        c = int(ca[grp[0]]); ident = str(names[c]); salt = salt_fn(c)
        M = T.matrix(ident, salt, version)
        W = T.matrix(ident + "#attacker-token", salt, version)
        A = T.apply(M, get_emb(V, a[grp])); Eb = get_emb(V, b[grp])
        out_c[grp] = np.einsum("ij,ij->i", A, T.apply(M, Eb))
        out_w[grp] = np.einsum("ij,ij->i", A, T.apply(W, Eb))
    return out_c, out_w


def _scenario_scores(V, T, ga, gb, ia, ib, salt_fn, version=0):
    sc, sw = _protected_scores(V, np.r_[ga, ia], np.r_[gb, ib], T, salt_fn, version)
    n = len(ga)
    return {"genuine": sc[:n], "impostor_stolen_token": sc[n:], "impostor_own_token": sw[n:]}


def _metrics(gen_c, imp_c, gen_t, imp_t, far, n_boot, seed):
    thr, resolvable = threshold_for_far(imp_c, far)
    eer, _ = eer_and_threshold(gen_t, imp_t)
    auc, lo, hi = auc_ci(gen_t, imp_t, min(int(n_boot), 100), seed)
    return {"threshold": float(thr), "FAR_%": 100 * float((imp_t >= thr).mean()), "FRR_%": 100 * float((gen_t < thr).mean()),
            "EER_%": 100 * eer, "AUC": auc, "AUC_lo": lo, "AUC_hi": hi, "far_resolvable": bool(resolvable)}


def _eval_pairs(cfg, V, sp, n_imp):
    from dataclasses import replace
    c2 = replace(cfg, n_impostor_pairs=int(n_imp))
    return make_pairs(V["codes"], sp["cal"], c2, cfg.seed + 10), make_pairs(V["codes"], sp["test"], c2, cfg.seed + 20)


def colour_report(cfg, name, n=300, seed=0, chroma_thr=3.0):
    """Share of sampled images that really carry colour (not grey-scale stored as 3 channels)."""
    d = ds_dir(cfg, name); man = pd.read_csv(d / "manifest.csv.gz"); root = dataset_root(cfg, name)
    idx = np.random.default_rng(seed).choice(len(man), min(n, len(man)), replace=False)
    flags = []
    for i in idx:
        im = read_image_bgr(str(root / man.relpath[int(i)]))
        if im is None:
            continue
        im = im.astype(np.int16)
        flags.append(float((np.abs(im[..., 0] - im[..., 1]) + np.abs(im[..., 1] - im[..., 2])).mean() / 2) > chroma_thr)
    pct = 100 * float(np.mean(flags)) if flags else float("nan")
    res = {"dataset": name, "sampled": len(flags), "colour_%": round(pct, 1), "channels": 3}
    _log(f"[{name}] colour check: {pct:.1f}% of {len(flags)} sampled images carry real colour"
         + ("" if pct >= 90 else "  <-- WARNING: many grey-scale images"))
    return res


def _unlinkability(V, sp, T, seed, n_ids=300, n_nonmated=3000):
    """Same person, two enrolments (new salt + version): are the two protected templates linkable?
    mated = same person, non-mated = different persons. AUC ~ 0.5 means the two score sets cannot be told apart."""
    rng = np.random.default_rng(seed)
    codes, names = V["codes"], V["names"]
    ids = rng.permutation(sp["test"])[:n_ids]
    pos = np.array([np.flatnonzero(codes == c)[0] for c in ids])
    E = get_emb(V, pos)
    t0 = np.empty_like(E); t1 = np.empty_like(E)
    for k, c in enumerate(ids):
        ident = str(names[c])
        t0[k] = T.protect(E[k], ident, _salt_fn(seed, 0)(c), 0)
        t1[k] = T.protect(E[k], ident, _salt_fn(seed, 1)(c), 1)            # re-enrolment: new salt, version+1
    mated = np.einsum("ij,ij->i", t0, t1)
    i = rng.integers(0, len(ids), n_nonmated); j = rng.integers(0, len(ids), n_nonmated)
    ok = i != j
    nonmated = np.einsum("ij,ij->i", t0[i[ok]], t1[j[ok]])
    from scipy.stats import rankdata
    r = rankdata(np.r_[mated, nonmated])
    auc = float((r[:len(mated)].sum() - len(mated) * (len(mated) + 1) / 2) / (len(mated) * len(nonmated)))
    return {"mated": mated, "nonmated": nonmated, "linkage_auc": auc,
            "mated_mean": float(mated.mean()), "nonmated_mean": float(nonmated.mean())}


def _known_pair_attack(V, sp, seed, dim, Ns=(1, 16, 64, 128, 256, 384, 512, 768, 1024), n_victims=200):
    """Worst case: ONE matrix shared by many users and the attacker holds N (embedding, template) pairs.
    Least squares recovers the matrix once N >= dim, then every template can be inverted."""
    rng = np.random.default_rng(seed)
    Tg = CancellableTransform(_eval_key(seed), dim=dim, kind="orthogonal")
    M = Tg.matrix("GLOBAL", b"\x00" * 16, 0)
    pool = rng.permutation(len(V["uid"]))
    n_victims = int(min(n_victims, max(10, len(pool) // 5)))
    Ns = tuple(n for n in Ns if n <= len(pool) - n_victims) or (1,)
    pool = np.r_[pool[:max(Ns)], pool[-n_victims:]]                       # victims never overlap the leaked pairs
    E = get_emb(V, pool); P = Tg.apply(M, E)
    Ev, Pv = E[-n_victims:], P[-n_victims:]
    res = {}
    for N in Ns:
        X = np.linalg.lstsq(E[:N], P[:N], rcond=None)[0]                  # E @ X ~ P   (X ~ M.T)
        rec = Pv @ np.linalg.pinv(X)
        rec /= np.linalg.norm(rec, axis=1, keepdims=True) + 1e-12
        res[int(N)] = float(np.einsum("ij,ij->i", rec, Ev).mean())
    return res


def _plot_cancellable(path, name, base, scen, unl, attack, dim, title_extra=""):
    import matplotlib
    matplotlib.use("Agg", force=False) if "ipykernel" not in sys.modules else None
    import matplotlib.pyplot as plt
    from sklearn.metrics import roc_curve
    C = {"base": "#52514e", "stolen": "#eb6834", "own": "#2a78d6", "unl": "#1baf7a"}
    fig, ax = plt.subplots(2, 3, figsize=(17, 9), dpi=110)
    fig.suptitle(f"{name}: cancellable face templates (salted pseudo-random projection){title_extra}", fontsize=13)
    gen = scen["genuine"]
    panels = [("Unprotected embedding", base["gen"], base["imp"], C["base"]),
              ("Protected - stolen token (worst case)", gen, scen["impostor_stolen_token"], C["stolen"]),
              ("Protected - impostor's own token", gen, scen["impostor_own_token"], C["own"])]
    for a, (t, g, i, col) in zip(ax[0], panels):
        bins = np.linspace(-0.4, 1.0, 71)
        a.hist(i, bins=bins, density=True, histtype="stepfilled", alpha=0.35, color=col, label="Impostor")
        a.hist(g, bins=bins, density=True, histtype="step", linewidth=2, color="#0b0b0b", label="Genuine")
        a.set_title(t, fontsize=11); a.set_xlabel("Correlation (cosine) score"); a.set_ylabel("Density")
        a.legend(frameon=False, loc="upper right"); a.grid(alpha=0.15)
    a = ax[1, 0]
    for lbl, g, i, col in (("Unprotected", base["gen"], base["imp"], C["base"]),
                           ("Stolen token", gen, scen["impostor_stolen_token"], C["stolen"]),
                           ("Own token", gen, scen["impostor_own_token"], C["own"])):
        y = np.r_[np.ones(len(g)), np.zeros(len(i))]; s = np.r_[g, i]
        fpr, tpr, _ = roc_curve(y, s)
        a.plot(np.maximum(fpr, 1e-7), tpr, color=col, linewidth=2, label=lbl)
    a.set_xscale("log"); a.set_xlim(1e-6, 1); a.set_ylim(0, 1.01)
    a.set_xlabel("False positive rate"); a.set_ylabel("True positive rate"); a.set_title("ROC"); a.legend(frameon=False, loc="lower right"); a.grid(alpha=0.15)
    a = ax[1, 1]
    bins = np.linspace(-0.4, 1.0, 71)
    a.hist(unl["nonmated"], bins=bins, density=True, histtype="stepfilled", alpha=0.35, color=C["unl"], label="Different persons")
    a.hist(unl["mated"], bins=bins, density=True, histtype="step", linewidth=2, color="#0b0b0b", label="Same person, re-enrolled")
    a.set_title(f"Unlinkability / revocation  (linkage AUC = {unl['linkage_auc']:.3f}; 0.5 = unlinkable)", fontsize=10)
    a.set_xlabel("Score between two protected templates"); a.set_ylabel("Density"); a.legend(frameon=False, loc="upper right"); a.grid(alpha=0.15)
    a = ax[1, 2]
    Ns = sorted(attack)
    a.plot(Ns, [attack[n] for n in Ns], marker="o", linewidth=2, color=C["stolen"])
    a.axvline(dim, linestyle="--", color="#52514e"); a.text(dim * 1.03, 0.05, f"N = dim = {dim}", color="#52514e")
    a.set_xscale("log"); a.set_xlim(0.8, max(Ns) * 1.8); a.set_ylim(-0.05, 1.05); a.set_xlabel("Leaked (embedding, template) pairs under ONE shared matrix")
    a.set_ylabel("cos(recovered, true embedding)"); a.set_title("Known-pair attack: why every user/version needs its own salt+key", fontsize=10); a.grid(alpha=0.15)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(path); plt.close(fig)
    return path


def evaluate_cancellable(cfg, name, kind="orthogonal", out_dim=None, prng="aesctr", n_imp=300_000,
                         master_key=None, plot=True, extras=True):
    """Full evaluation of salted pseudo-random-projection templates on one prepared dataset
    (uses the SAME identity-disjoint calibration/test split as the main protocol)."""
    V = load_valid(cfg, name); sp = split_identities(V, cfg)
    dim = int(V["E"].shape[1])
    T = CancellableTransform(master_key or _eval_key(cfg.seed), dim=dim, out_dim=out_dim, kind=kind, prng=prng)
    calp, tstp = _eval_pairs(cfg, V, sp, n_imp)
    (cga, cgb), (cia, cib) = calp
    (tga, tgb), (tia, tib) = tstp
    sf = _salt_fn(cfg.seed, 0)
    _log(f"[{name}] cancellable: {kind} projection {dim}->{T.out_dim}, PRNG={prng}; "
         f"{len(tga):,} genuine / {len(tia):,} impostor test pairs")
    cal = _scenario_scores(V, T, cga, cgb, cia, cib, sf)
    tst = _scenario_scores(V, T, tga, tgb, tia, tib, sf)
    base_cal = {"gen": score_pairs(V, cga, cgb), "imp": score_pairs(V, cia, cib)}
    base_tst = {"gen": score_pairs(V, tga, tgb), "imp": score_pairs(V, tia, tib)}
    rows = {
        "unprotected": _metrics(base_cal["gen"], base_cal["imp"], base_tst["gen"], base_tst["imp"], cfg.target_far, cfg.n_boot, cfg.seed),
        "protected_stolen_token": _metrics(cal["genuine"], cal["impostor_stolen_token"], tst["genuine"], tst["impostor_stolen_token"], cfg.target_far, cfg.n_boot, cfg.seed),
        "protected_own_token": _metrics(cal["genuine"], cal["impostor_own_token"], tst["genuine"], tst["impostor_own_token"], cfg.target_far, cfg.n_boot, cfg.seed),
    }
    out = {"dataset": name, "kind": kind, "dim": dim, "out_dim": T.out_dim, "prng": prng, "target_far": cfg.target_far,
           "n_test_identities": int(len(sp["test"])), "scenarios": rows}
    if extras:
        unl = _unlinkability(V, sp, T, cfg.seed)
        att = _known_pair_attack(V, sp, cfg.seed, dim)
        out["unlinkability"] = {k: unl[k] for k in ("linkage_auc", "mated_mean", "nonmated_mean")}
        out["known_pair_attack_cos"] = att
        if plot:
            res = Path(cfg.work_dir) / "results"; res.mkdir(parents=True, exist_ok=True)
            out["figure"] = str(_plot_cancellable(res / f"{name}_cancellable.png", name, base_tst, tst, unl, att, dim,
                                                   f"  [{kind} {dim}->{T.out_dim}, {prng}]"))
    res = Path(cfg.work_dir) / "results"; res.mkdir(parents=True, exist_ok=True)
    (res / f"{name}_cancellable.json").write_text(json.dumps(out, indent=2, default=float))
    for k, v in rows.items():
        _log(f"[{name}] {k:24s} AUC={v['AUC']:.5f}  FAR={v['FAR_%']:.4f}%  FRR={v['FRR_%']:.3f}%  EER={v['EER_%']:.3f}%")
    if extras:
        _log(f"[{name}] unlinkability: linkage AUC={out['unlinkability']['linkage_auc']:.3f} (0.5 = unlinkable); "
             f"known-pair attack cos @N=1: {att[1]:.2f}, @N={dim}: {att.get(min(att, key=lambda n: abs(n - dim)), float('nan')):.2f}")
    return out


def cancellable_ablation(cfg, name, dims=(512, 384, 256, 128, 64), kinds=("orthogonal", "gaussian"), prngs=("aesctr",), n_imp=150_000):
    """Accuracy of the protected system versus projection size / type / PRNG (stolen-token = pure accuracy cost)."""
    V = load_valid(cfg, name); sp = split_identities(V, cfg)
    full = int(V["E"].shape[1])
    calp, tstp = _eval_pairs(cfg, V, sp, n_imp)
    (cga, cgb), (cia, cib) = calp
    (tga, tgb), (tia, tib) = tstp
    rows = []
    b = _metrics(score_pairs(V, cga, cgb), score_pairs(V, cia, cib), score_pairs(V, tga, tgb), score_pairs(V, tia, tib),
                 cfg.target_far, cfg.n_boot, cfg.seed)
    rows.append({"dataset": name, "variant": "unprotected", "out_dim": full, "AUC": b["AUC"], "EER_%": b["EER_%"], "FRR_%": b["FRR_%"], "FAR_%": b["FAR_%"]})
    for kind in kinds:
        for prng in prngs:
            for k in dims:
                if kind == "orthogonal" and k > full:
                    continue
                T = CancellableTransform(_eval_key(cfg.seed), dim=full, out_dim=k, kind=kind, prng=prng)
                sf = _salt_fn(cfg.seed, 0)
                cal = _scenario_scores(V, T, cga, cgb, cia, cib, sf); tst = _scenario_scores(V, T, tga, tgb, tia, tib, sf)
                m = _metrics(cal["genuine"], cal["impostor_stolen_token"], tst["genuine"], tst["impostor_stolen_token"], cfg.target_far, cfg.n_boot, cfg.seed)
                mo = _metrics(cal["genuine"], cal["impostor_own_token"], tst["genuine"], tst["impostor_own_token"], cfg.target_far, cfg.n_boot, cfg.seed)
                rows.append({"dataset": name, "variant": f"{kind}/{prng} (stolen token)", "out_dim": k, "AUC": m["AUC"],
                             "EER_%": m["EER_%"], "FRR_%": m["FRR_%"], "FAR_%": m["FAR_%"]})
                rows.append({"dataset": name, "variant": f"{kind}/{prng} (own token)", "out_dim": k, "AUC": mo["AUC"],
                             "EER_%": mo["EER_%"], "FRR_%": mo["FRR_%"], "FAR_%": mo["FAR_%"]})
                _log(f"[{name}] ablation {kind:10s} k={k:4d}  stolen-token AUC={m['AUC']:.5f} EER={m['EER_%']:.3f}%   own-token EER={mo['EER_%']:.3f}%")
    df = pd.DataFrame(rows)
    df.to_csv(Path(cfg.work_dir) / "results" / f"{name}_cancellable_ablation.csv", index=False)
    return df


def cancellable_vault_demo(cfg, name, n=40):
    """Store PROTECTED templates (salt + version + projected vector) in the PQ vault, verify through it, then REVOKE one
    identity (new salt, version+1) and show the old template no longer matches while the re-issued one does."""
    V = load_valid(cfg, name); sp = split_identities(V, cfg)
    dim = int(V["E"].shape[1]); T = CancellableTransform(_eval_key(cfg.seed), dim=dim)
    codes, names = V["codes"], V["names"]
    ids = [int(c) for c in sp["test"] if (codes == c).sum() >= 2][:n]
    vdir = Path(cfg.work_dir) / "cancellable_vault" / re.sub(r"[^A-Za-z0-9_.-]+", "_", name)
    if vdir.exists():
        shutil.rmtree(vdir)
    vault = PQVault(vdir); pw = get_passphrase(cfg); vault.initialize(pw)
    (cga, cgb), (cia, cib) = make_pairs(V["codes"], sp["cal"], cfg, cfg.seed + 10)
    cal = _scenario_scores(V, T, cga, cgb, cia, cib, _salt_fn(cfg.seed, 0))
    thr, _ = threshold_for_far(cal["impostor_own_token"], max(cfg.target_far, 1e-3))
    items, probes = [], {}
    for c in ids:
        p = np.flatnonzero(codes == c); ident = str(names[c]); salt = _salt_fn(cfg.seed, 0)(c)
        items.append((f"{name}:{ident}", "ctemplate", ident, name, T.pack(T.protect(get_emb(V, p[:1])[0], ident, salt, 0), salt, 0)))
        probes[c] = get_emb(V, p[1:2])[0]
    vault.add_many(items)

    def verify(c, probe_emb):
        ident = str(names[c]); vec, salt, ver = T.unpack(vault.get(f"{name}:{ident}", "ctemplate"))
        return float(T.protect(probe_emb, ident, salt, ver) @ vec)       # probe re-projected with (key, salt, version)

    genuine = np.array([verify(c, probes[c]) for c in ids])
    impostor = np.array([verify(c, probes[ids[(k + 1) % len(ids)]]) for k, c in enumerate(ids)])
    c0 = ids[0]; ident0 = str(names[c0]); p0 = np.flatnonzero(codes == c0)
    old_vec, old_salt, old_ver = T.unpack(vault.get(f"{name}:{ident0}", "ctemplate"))
    new_salt = _salt_fn(cfg.seed, 1)(c0)                                    # REVOCATION: new salt + version
    vault.add(f"{name}:{ident0}", "ctemplate", ident0, name, T.pack(T.protect(get_emb(V, p0[:1])[0], ident0, new_salt, 1), new_salt, 1))
    after = verify(c0, probes[c0])
    leaked_vs_new = float(old_vec @ T.unpack(vault.get(f"{name}:{ident0}", "ctemplate"))[0])
    res = {"enrolled": len(ids), "mean_genuine": float(genuine.mean()), "mean_impostor": float(impostor.mean()),
           "genuine_accept_%": 100 * float((genuine >= thr).mean()), "impostor_accept_%": 100 * float((impostor >= thr).mean()),
           "threshold": float(thr), "after_revocation_genuine_score": after, "old_vs_reissued_template_cos": leaked_vs_new}
    _log(f"[{name}] vault: genuine accepted {res['genuine_accept_%']:.1f}% / impostor accepted {res['impostor_accept_%']:.1f}% (thr {thr:.3f}); "
         f"after revoking '{ident0}': new-template genuine score {after:.3f}, leaked-old-vs-new cos {leaked_vs_new:.3f}")
    vault.lock()
    return res


def selftest_cancellable(cfg=None):
    """Pure-numpy checks of the projection (+ end-to-end on the self-test dataset when cfg is given)."""
    rng = np.random.default_rng(1)
    d = 128
    E = rng.standard_normal((200, d)).astype(np.float32); E /= np.linalg.norm(E, axis=1, keepdims=True)
    for prng in ("aesctr", "pcg64"):
        T = CancellableTransform(b"k" * 32, dim=d, prng=prng)
        s1, s2 = b"\x01" * 16, b"\x02" * 16
        M = T.matrix("alice", s1, 0)
        assert np.allclose(M @ M.T, np.eye(d), atol=1e-4), "projection is not orthogonal"
        assert np.array_equal(M, T.matrix("alice", s1, 0)), "projection is not deterministic"
        A, B = T.apply(M, E[:100]), T.apply(M, E[100:])
        assert np.allclose(np.einsum("ij,ij->i", A, B), np.einsum("ij,ij->i", E[:100], E[100:]), atol=1e-4), "cosine not preserved"
        for other in (T.matrix("alice", s2, 0), T.matrix("alice", s1, 1), T.matrix("bob", s1, 0),
                      CancellableTransform(b"z" * 32, dim=d, prng=prng).matrix("alice", s1, 0)):
            x = np.einsum("ij,ij->i", T.apply(M, E), T.apply(other, E))
            assert abs(x.mean()) < 0.05 and x.std() < 0.2, "different salt/version/user/key must give an uncorrelated template"
    G = CancellableTransform(b"k" * 32, dim=d, out_dim=64, kind="gaussian")
    Mg = G.matrix("x", b"\x03" * 16)
    assert Mg.shape == (64, d)
    blob = G.pack(G.apply(Mg, E[0]), b"\x03" * 16, 7)
    vec, salt, ver = G.unpack(blob)
    assert ver == 7 and salt == b"\x03" * 16 and np.allclose(vec, G.apply(Mg, E[0]))
    _log("CANCELLABLE transform checks passed")
    if cfg is not None:
        r = evaluate_cancellable(cfg, "synthetic", n_imp=20_000, plot=True)
        assert r["scenarios"]["protected_stolen_token"]["AUC"] >= r["scenarios"]["unprotected"]["AUC"] - 0.02
        assert r["scenarios"]["protected_own_token"]["EER_%"] <= 10
        assert r["unlinkability"]["linkage_auc"] < 0.7
        v = cancellable_vault_demo(cfg, "synthetic", n=15)
        assert v["old_vs_reissued_template_cos"] < 0.5 and v["genuine_accept_%"] > 80
    _log("CANCELLABLE SELF-TEST PASSED")


# %%
# ============================================================
# 10. ORCHESTRATION
# ============================================================
ALL_STAGES = ("prepare", "embed", "calibrate", "test", "identify", "vault", "audit", "report", "export")


def run_all(cfg, stages=ALL_STAGES):
    failed = {}
    Path(cfg.work_dir).mkdir(parents=True, exist_ok=True)
    (Path(cfg.work_dir) / "config.json").write_text(json.dumps(asdict(cfg), indent=2, default=str))
    for name in cfg.datasets:
        try:
            if "prepare" in stages:
                root, spec = prepare_dataset(cfg, name)
                build_manifest(cfg, name, root, spec)
                # remember root even for cached manifests
                meta = ds_dir(cfg, name) / "meta.json"
                if meta.exists():
                    m = json.loads(meta.read_text()); m["root"] = str(Path(root).resolve()); meta.write_text(json.dumps(m, indent=2))
            if "embed" in stages:
                extract_embeddings(cfg, name)
            if "calibrate" in stages:
                calibrate(cfg, name)
            if "test" in stages:
                evaluate_test(cfg, name)
            if "identify" in stages:
                evaluate_identification(cfg, name)
            if "vault" in stages:
                vault_demo(cfg, name)
        except Exception as e:
            _log(f"[{name}] FAILED: {type(e).__name__}: {e}")
            failed[name] = f"{type(e).__name__}: {e}"
            if len(cfg.datasets) == 1:
                raise
    rep = None
    if "export" in stages:
        pass   # exported after audit/report below so the model card contains the final metrics
    if failed:
        _log("DATASETS THAT FAILED (the rest were processed): " + ", ".join(failed))
    if "audit" in stages:
        rep = audit_all(cfg)
    if "report" in stages:
        df = summarize(cfg)
        plot_results(cfg)
        try:
            from IPython.display import display
            display(df)
        except Exception:
            print(df.to_string(index=False))
    if "export" in stages:
        if frozen_path(cfg).exists():
            export_model_bundle(cfg)
        else:
            _log("export skipped: no frozen thresholds (calibration did not run)")
    return rep


# %%
# ============================================================
# 11. SELF-TEST (no downloads, no GPU, ~1 minute): synthetic folders + fake embedder exercise EVERY stage
# ============================================================
def selftest(work="./sentinel_selftest", n_ids=120, per_id=8, workers=2):
    import cv2
    work = Path(work)
    if work.exists():
        shutil.rmtree(work)
    root = work / "synthetic_faces"
    rng = np.random.default_rng(0)
    for i in range(n_ids):
        d = root / f"person_{i:04d}"; d.mkdir(parents=True)
        for k in range(per_id):
            cv2.imwrite(str(d / f"{k}.png"), rng.integers(0, 255, (16, 16), dtype=np.uint8))
    os.environ.setdefault("SENTINEL_VAULT_PASSPHRASE", "selftest-passphrase")
    cfg = Config(work_dir=str(work / "work"), datasets=["synthetic"], embedder="fake", n_workers=workers,
                 custom_datasets={"synthetic": {"kind": "local", "path": str(root)}}, n_boot=50, vault_demo_probes=200)
    # interrupt-and-resume test: run embed on a partial pending set, then finish
    run_all(cfg, stages=("prepare",))
    d = ds_dir(cfg, "synthetic"); man_n = len(pd.read_csv(d / "manifest.csv.gz"))
    paths = {"root": str(root), "manifest": str(d / "manifest.csv.gz"), "emb": str(d / "emb.npy"),
             "status": str(d / "status.npy"), "score": str(d / "score.npy")}
    extract_embeddings(cfg, "synthetic")                                   # full run
    st = np.load(d / "status.npy", mmap_mode="r+"); st[: man_n // 3] = ST_PENDING; st.flush()   # simulate crash
    extract_embeddings(cfg, "synthetic")                                   # resume
    assert (np.asarray(np.load(d / "status.npy")) != ST_PENDING).all()
    rep = run_all(cfg, stages=("calibrate", "test", "identify", "vault", "audit", "report", "export"))
    assert rep["n_errors"] == 0, rep["findings"]
    zpath = Path(cfg.work_dir) / "sentinel_face_identity_model_bundle.zip"
    assert zpath.exists(), "model bundle zip missing"
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
        assert any(n.endswith("model_card.json") for n in names) and not any("keys.json" in n or "vault.db" in n for n in names), \
            "bundle must contain the model card and NO vault keys/data"
    assert rep["crypto_negative_tests"]["all_passed"]
    _log("SELF-TEST PASSED")
    return cfg


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Sentinel face identity pipeline")
    ap.add_argument("--work", default="./sentinel_work")
    ap.add_argument("--datasets", nargs="+", default=["lfw", "orl"])
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--mode", default="detect", choices=["detect", "aligned112"])
    ap.add_argument("--det-size", type=int, default=640)
    ap.add_argument("--max-identities", type=int, default=None)
    ap.add_argument("--max-images-per-identity", type=int, default=None)
    ap.add_argument("--max-images", type=int, default=None)
    ap.add_argument("--target-far", type=float, default=1e-3)
    ap.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"])
    ap.add_argument("--stages", nargs="+", default=list(ALL_STAGES))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
    else:
        run_all(Config(work_dir=a.work, datasets=a.datasets, n_workers=a.workers, mode=a.mode,
                       det_size=(a.det_size, a.det_size), max_identities=a.max_identities,
                       max_images_per_identity=a.max_images_per_identity, max_images=a.max_images,
                       target_far=a.target_far, device=a.device), stages=tuple(a.stages))

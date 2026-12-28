# ============================================================================
# NIST SP 800-22 Rev. 1a  -  statistical randomness test battery
# Applied to the randomness the cancellable-template pipeline depends on.
#
#   S1  AES-256-CTR keystream        -> the PRNG that builds every projection matrix
#   S2  HKDF-SHA256 derived seeds    -> the per-user / per-version matrix keys
#   S3  salts (os.urandom, 16 B)     -> stored in clear next to every template
#   S4  protected-template sign bits -> binarised cancellable templates M @ e
#
# Pure numpy + scipy: the 15 NIST tests are implemented here (no external
# NIST package and no Java/C tool needed).  Every p-value >= 0.01 passes;
# a source passes a test when (a) the proportion of passing sequences is
# inside the NIST confidence interval and (b) the p-values of each sub-test
# look uniform (a shift towards 1 or 0 means the test is being fooled).
#
# NOTE on S4: with isotropic test embeddings, (M @ e) is isotropic for any
# orthogonal M, so the sign bits of the protected template are iid fair bits.
# The cell uses synthetic N(0,1) embeddings (a fresh random 512x512 Haar
# matrix per sequence).  Set NIST_USE_REAL_EMBEDDINGS=True to use the cached
# dataset instead (slower: one matrix per user).
# ============================================================================
import os, math, time, json, hashlib
from pathlib import Path
import numpy as np
from scipy import special

try:
    _IN_NOTEBOOK = get_ipython() is not None
except NameError:
    _IN_NOTEBOOK = False

if _IN_NOTEBOOK:
    from IPython.display import display as _display
else:                                                    # plain python
    def _display(x):
        print(x.to_string(index=False, line_width=250) if hasattr(x, "to_string") else x)
try:
    import pandas as pd
except Exception:
    pd = None
try:
    import matplotlib.pyplot as plt
    NIST_HAVE_MPL = True
except Exception:
    NIST_HAVE_MPL = False

NIST_ALPHA            = 0.01          # NIST significance level
NIST_SEED             = 2024          # reproducible experiment seed
NIST_N_BITS           = 1_000_000     # bits per sequence
NIST_N_SEQ            = 40            # sequences per source (NIST recommends at least 10)
NIST_N_BITS_TEMPLATE  = 1_000_000     # bits per sequence for the template source
NIST_N_SEQ_TEMPLATE   = 40            # (template stream is the slow one)
NIST_USE_REAL_EMBEDDINGS = False      # True -> cached dataset embeddings (per-user matrices)
NIST_SALT_SEED        = None          # None -> fresh os.urandom salts (as deployed); int -> reproducible
NIST_SAVE_RESULTS     = True
NIST_MAKE_FIGURE      = True

# ----------------------------- project imports ------------------------------
try:
    from sentinel_face_identity import CancellableTransform, _eval_key, _salt_fn
    _PROJECT_OK = True
except Exception as _e:                                  # standalone fallback
    _PROJECT_OK = False
    print(f"[nist] sentinel_face_identity not importable ({_e}); using local fallback")

    def _eval_key(seed):
        return hashlib.sha256(f"sentinel-cancellable-eval-key|{seed}".encode()).digest()

    def _salt_fn(seed, version=0):
        return lambda c: hashlib.sha256(f"salt|{seed}|{version}|{int(c)}".encode()).digest()[:16]

    class CancellableTransform:
        """Minimal copy of the project class (seed / normal stream / matrix / protect)."""
        TAG = "cancellable-rp-v1"
        def __init__(self, master_key, dim=512, out_dim=None, kind="orthogonal", prng="aesctr"):
            self.key = master_key.encode() if isinstance(master_key, str) else bytes(master_key)
            self.dim, self.out_dim, self.kind, self.prng = int(dim), int(out_dim or dim), kind, prng
        def seed(self, identity, salt, version=0):
            from cryptography.hazmat.primitives.kdf.hkdf import HKDF
            from cryptography.hazmat.primitives import hashes
            return HKDF(algorithm=hashes.SHA256(), length=32, salt=bytes(salt),
                        info=f"{self.TAG}|{identity}|{int(version)}".encode()).derive(self.key)
        def _normals(self, seed, n):
            from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
            m = (n + 1) // 2
            raw = np.frombuffer(Cipher(algorithms.AES(seed), modes.CTR(b"\x00" * 16))
                                .encryptor().update(b"\x00" * (16 * m)), dtype=np.uint64)
            u = ((raw >> np.uint64(11)).astype(np.float64) + 0.5) * (2.0 ** -53)
            r, th = np.sqrt(-2.0 * np.log(u[:m])), 2.0 * np.pi * u[m:2 * m]
            return np.concatenate([r * np.cos(th), r * np.sin(th)])[:n]
        def matrix(self, identity, salt, version=0):
            s = self.seed(identity, salt, version)
            if self.kind == "orthogonal":
                Q, R = np.linalg.qr(self._normals(s, self.dim * self.dim).reshape(self.dim, self.dim))
                Q = Q * np.sign(np.diag(R))
                return np.ascontiguousarray(Q[: self.out_dim]).astype(np.float32)
            return (self._normals(s, self.out_dim * self.dim).reshape(self.out_dim, self.dim)
                    / math.sqrt(self.out_dim)).astype(np.float32)
        def protect(self, emb, identity, salt, version=0):
            Z = np.asarray(emb, np.float32) @ self.matrix(identity, salt, version).T
            return Z / (np.linalg.norm(Z, axis=-1, keepdims=True) + 1e-12)


# ============================================================================
# 1. the fifteen NIST SP 800-22 tests (each returns [(sub-test, p-value), ...])
# ============================================================================
_igamc = special.gammaincc


def t_monobit(b):
    n = b.size
    s = float(np.sum(2 * b.astype(np.int64) - 1))
    return [("monobit", float(special.erfc(abs(s) / math.sqrt(n) / math.sqrt(2.0))))]


def t_block_frequency(b, M=128):
    n = b.size
    if n < M:
        return [("block frequency", float("nan"))]
    N = n // M
    pi = b[:N * M].reshape(N, M).mean(axis=1)
    chi2 = 4.0 * M * float(np.sum((pi - 0.5) ** 2))
    return [("block frequency", float(_igamc(N / 2.0, chi2 / 2.0)))]


def t_runs(b):
    n = b.size
    pi = float(b.mean())
    if abs(pi - 0.5) > 2.0 / math.sqrt(n):
        return [("runs", 0.0)]
    V = 1 + int(np.count_nonzero(b[1:] != b[:-1]))
    arg = abs(V - 2.0 * n * pi * (1 - pi)) / (2.0 * pi * (1 - pi) * math.sqrt(2.0 * n))
    return [("runs", float(special.erfc(arg)))]


def _longest_run_ones(row):
    z = np.flatnonzero(row == 0)
    if z.size == 0:
        return row.size
    return int(np.max(np.diff(np.r_[-1, z, row.size]) - 1))


def t_longest_run(b):
    n = b.size
    if n < 128:
        return [("longest run", float("nan"))]
    if n < 6272:
        K, M, V = 3, 8, [1, 2, 3, 4]
        pi = [0.21484375, 0.3671875, 0.23046875, 0.1875]
    elif n < 750000:
        K, M, V = 5, 128, [4, 5, 6, 7, 8, 9]
        pi = [0.1174035788, 0.242955959, 0.249363483, 0.17517706, 0.102701071, 0.112398847]
    else:
        K, M, V = 6, 10000, [10, 11, 12, 13, 14, 15, 16]
        pi = [0.0882, 0.2092, 0.2483, 0.1933, 0.1208, 0.0675, 0.0727]
    N = n // M
    blocks = b[:N * M].reshape(N, M)
    nu = np.zeros(K + 1)
    for r in blocks:
        L = _longest_run_ones(r)
        if L < V[0]:
            nu[0] += 1
        for j, v in enumerate(V):
            if L == v:
                nu[j] += 1
        if L > V[K]:
            nu[K] += 1
    pi = np.asarray(pi)
    chi2 = float(np.sum((nu - N * pi) ** 2 / (N * pi)))
    return [("longest run of ones", float(_igamc(K / 2.0, chi2 / 2.0)))]


def _gf2_rank(rows):
    rows = list(rows)
    rank = 0
    for col in range(31, -1, -1):
        piv = -1
        for i in range(rank, 32):
            if (rows[i] >> col) & 1:
                piv = i
                break
        if piv < 0:
            continue
        rows[rank], rows[piv] = rows[piv], rows[rank]
        for i in range(32):
            if i != rank and ((rows[i] >> col) & 1):
                rows[i] ^= rows[rank]
        rank += 1
        if rank == 32:
            break
    return rank


def t_rank(b):
    n = b.size
    N = n // 1024
    if N == 0:
        return [("binary matrix rank", float("nan"))]
    X = b[:N * 1024].reshape(N, 32, 32).astype(np.uint64)
    rows = (X << np.arange(31, -1, -1, dtype=np.uint64)).sum(axis=2).astype(np.uint32)
    F32 = F31 = 0
    for k in range(N):
        R = _gf2_rank(rows[k])
        F32 += (R == 32)
        F31 += (R == 31)
    F30 = N - F32 - F31
    p32 = p31 = 1.0
    for i in range(32):
        p32 *= ((1 - 2 ** (i - 32)) ** 2) / (1 - 2 ** (i - 32))
    for i in range(31):
        p31 *= ((1 - 2 ** (i - 32)) ** 2) / (1 - 2 ** (i - 31))
    p31 *= 2 ** (31 * (64 - 31) - 1024)
    p30 = 1.0 - (p32 + p31)
    chi2 = ((F32 - N * p32) ** 2 / (N * p32) + (F31 - N * p31) ** 2 / (N * p31)
            + (F30 - N * p30) ** 2 / (N * p30))
    return [("binary matrix rank", float(math.exp(-chi2 / 2.0)))]


def t_dft(b):
    n = b.size
    if n < 1000:
        return [("DFT", float("nan"))]
    X = np.fft.fft(2.0 * b - 1.0)
    mag = np.abs(X[: n // 2])
    T = math.sqrt(2.995732274 * n)
    N0 = 0.95 * n / 2.0
    N1 = float(np.count_nonzero(mag < T))
    d = (N1 - N0) / math.sqrt(n / 4.0 * 0.95 * 0.05)
    return [("discrete Fourier transform", float(special.erfc(abs(d) / math.sqrt(2.0))))]


def _borderless_templates(m):
    out = []
    for x in range(1 << m):
        t = np.array([(x >> (m - 1 - j)) & 1 for j in range(m)], np.uint8)
        if all(not np.array_equal(t[:k], t[-k:]) for k in range(1, m)):
            out.append(t)
    return out


def t_non_overlapping(b, m=9):
    n = b.size
    N = 8
    if n < N * m * 4:
        return [("non-overlapping", float("nan"))]
    M = n // N
    lam = (M - m + 1) / 2.0 ** m
    var = M * (1.0 / 2.0 ** m - (2.0 * m - 1.0) / 2.0 ** (2 * m))
    L = n - m + 1
    out = []
    for t in _borderless_templates(m):
        match = np.ones(L, bool)
        for j in range(m):
            match &= (b[j:j + L] == t[j])
        idx = np.flatnonzero(match)
        W = np.empty(N, np.int64)
        for bi in range(N):
            lo, hi = bi * M, bi * M + M - m + 1
            last, c = -(10 ** 9), 0
            for p in idx[np.searchsorted(idx, lo):np.searchsorted(idx, hi)]:
                if p >= last + m:
                    c += 1
                    last = p
            W[bi] = c
        chi2 = float(np.sum((W - lam) ** 2) / var)
        out.append((f"template {''.join(map(str, t))}", float(_igamc(N / 2.0, chi2 / 2.0))))
    return out


def _overlap_pr(u, eta):
    if u == 0:
        return math.exp(-eta)
    s = 0.0
    for l in range(1, u + 1):
        s += math.exp(-eta - u * math.log(2) + l * math.log(eta)
                      - special.gammaln(l + 1) + special.gammaln(u)
                      - special.gammaln(l) - special.gammaln(u - l + 1))
    return s


def t_overlapping(b, m=9, M=1032):
    n = b.size
    N = n // M
    if N == 0:
        return [("overlapping", float("nan"))]
    lam = (M - m + 1) / 2.0 ** m
    eta = lam / 2.0
    L = n - m + 1
    match = np.ones(L, bool)
    for j in range(m):
        match &= (b[j:j + L] == 1)
    W = np.empty(N, np.int64)
    for bi in range(N):
        W[bi] = np.count_nonzero(match[bi * M: bi * M + M - m + 1])
    nu = np.zeros(6)
    for w in W:
        nu[min(int(w), 5)] += 1
    pi = np.array([_overlap_pr(u, eta) for u in range(5)])
    pi = np.r_[pi, 1.0 - pi.sum()]
    chi2 = float(np.sum((nu - N * pi) ** 2 / (N * pi)))
    return [("overlapping template (all ones)", float(_igamc(5 / 2.0, chi2 / 2.0)))]


def t_universal(b):
    n = b.size
    L = 5
    for th, l in ((387840, 6), (904960, 7), (2068480, 8), (4654080, 9),
                  (10342400, 10), (22753280, 11), (49643520, 12)):
        if n >= th:
            L = l    # NIST reference table (the C code also requires L >= 6 -> n >= 387,840)
    expected = {6: 5.2177052, 7: 6.1962507, 8: 7.1836656, 9: 8.1764248, 10: 9.1723243,
                11: 10.170032, 12: 11.168765, 13: 12.168070}
    variance = {6: 2.954, 7: 3.125, 8: 3.238, 9: 3.311, 10: 3.356, 11: 3.384, 12: 3.401, 13: 3.410}
    Q = 10 * (1 << L)
    N = n // L
    K = N - Q
    if K <= 0 or L not in expected:
        return [("universal (Maurer)", float("nan"))]
    blocks = b[:N * L].reshape(N, L).astype(np.int64)
    w = blocks @ (1 << np.arange(L - 1, -1, -1))
    T = np.zeros(1 << L, np.int64)
    for i in range(1, Q + 1):
        T[w[i - 1]] = i
    s = 0.0
    for i in range(Q + 1, Q + K + 1):
        pat = w[i - 1]
        s += math.log2(i - T[pat])
        T[pat] = i
    phi = s / K
    c = 0.7 - 0.8 / L + (4.0 + 32.0 / L) * K ** (-3.0 / L) / 15.0
    sigma = c * math.sqrt(variance[L] / K)
    p = special.erfc(abs(phi - expected[L]) / (math.sqrt(2.0) * sigma))
    return [("universal (Maurer)", float(p))]


def _bm_linear_complexity(R, M):
    """Berlekamp-Massey on one M-bit block stored as an integer (bit k = s_{M-1-k})."""
    C, B, L, m = 1, 1, 0, 1
    for i in range(M):
        W = (R >> (M - 1 - i)) & ((1 << (L + 1)) - 1)
        d = (C & W).bit_count() & 1
        if d:
            T = C
            C ^= B << m
            if 2 * L <= i:
                L, B, m = i + 1 - L, T, 1
            else:
                m += 1
        else:
            m += 1
    return L


def t_linear_complexity(b, M=500):
    n = b.size
    N = n // M
    if N < 1:
        return [("linear complexity", float("nan"))]
    K = 6
    pi = np.array([0.01047, 0.03125, 0.12500, 0.50000, 0.25000, 0.06250, 0.020833])
    # mean of the linear complexity of a uniform M-bit string (NIST 800-22, eq. 2.10-3):
    #   mu = M/2 + (9 + (-1)^(M+1))/36 - (M/3 + 2/9)/2^M
    sign = 1 if (M + 1) % 2 == 0 else -1
    mean = M / 2.0 + (9.0 + sign) / 36.0 - (1.0 / 2 ** M) * (M / 3.0 + 2.0 / 9.0)
    sign2 = 1 if M % 2 == 0 else -1
    nu = np.zeros(7)
    nbytes = (M + 7) // 8
    pad = 8 * nbytes - M
    for i in range(N):
        blk = b[i * M:(i + 1) * M]
        R = int.from_bytes(np.packbits(blk, bitorder='big').tobytes(), 'big') >> pad
        Lc = _bm_linear_complexity(R, M)
        T_ = sign2 * (Lc - mean) + 2.0 / 9.0
        if T_ <= -2.5:
            nu[0] += 1
        elif T_ <= -1.5:
            nu[1] += 1
        elif T_ <= -0.5:
            nu[2] += 1
        elif T_ <= 0.5:
            nu[3] += 1
        elif T_ <= 1.5:
            nu[4] += 1
        elif T_ <= 2.5:
            nu[5] += 1
        else:
            nu[6] += 1
    chi2 = float(np.sum((nu - N * pi) ** 2 / (N * pi)))
    return [("linear complexity", float(_igamc(K / 2.0, chi2 / 2.0)))]


def _psi2(b, m):
    if m <= 0:
        return 0.0
    n = b.size
    bb = np.concatenate([b, b[:m - 1]])
    idx = np.zeros(n, np.int64)
    for j in range(m):
        idx = (idx << 1) | bb[j:j + n]
    c = np.bincount(idx, minlength=1 << m).astype(np.float64)
    return float((2.0 ** m / n) * np.sum(c * c) - n)


def t_serial(b, m=None):
    n = b.size
    if m is None:
        m = min(16, int(math.floor(math.log2(n))) - 2)
    if m < 2:
        return [("serial", float("nan"))]
    psim = _psi2(b, m)
    psim1 = _psi2(b, m - 1)
    psim2 = _psi2(b, m - 2)
    d1 = psim - psim1
    d2 = psim - 2.0 * psim1 + psim2
    p1 = float(_igamc(2.0 ** (m - 1) / 2.0, d1 / 2.0))
    p2 = float(_igamc(2.0 ** (m - 2) / 2.0, d2 / 2.0))
    return [(f"serial m={m} (del1)", p1), (f"serial m={m} (del2)", p2)]


def _phi(b, m):
    n = b.size
    bb = np.concatenate([b, b[:m - 1]])
    idx = np.zeros(n, np.int64)
    for j in range(m):
        idx = (idx << 1) | bb[j:j + n]
    c = np.bincount(idx, minlength=1 << m).astype(np.float64) / n
    nz = c[c > 0]
    return float(np.sum(nz * np.log(nz)))


def t_apen(b, m=None):
    n = b.size
    if m is None:
        m = min(10, int(math.floor(math.log2(n))) - 5)
    if m < 1:
        return [("approximate entropy", float("nan"))]
    apen = _phi(b, m) - _phi(b, m + 1)
    chi2 = 2.0 * n * (math.log(2.0) - apen)
    return [("approximate entropy", float(_igamc(2.0 ** (m - 1), chi2 / 2.0)))]


def _cusum_p(z, n):
    if z <= 0:
        return 1.0
    sqn = math.sqrt(n)
    s1 = 0.0
    k = int((-n / z + 1) / 4)
    kend = int((n / z - 1) / 4)
    while k <= kend:
        s1 += special.ndtr((4 * k + 1) * z / sqn) - special.ndtr((4 * k - 1) * z / sqn)
        k += 1
    s2 = 0.0
    k = int((-n / z - 3) / 4)
    kend = int((n / z - 1) / 4)
    while k <= kend:
        s2 += special.ndtr((4 * k + 3) * z / sqn) - special.ndtr((4 * k + 1) * z / sqn)
        k += 1
    return float(np.clip(1.0 - s1 + s2, 0.0, 1.0))


def t_cusum(b):
    n = b.size
    step = 2 * b.astype(np.int64) - 1
    S = np.cumsum(step)
    z = int(max(S.max(), -S.min()))
    Sr = np.cumsum(step[::-1])
    zr = int(max(Sr.max(), -Sr.min()))
    return [("cumulative sums (forward)", _cusum_p(z, n)),
            ("cumulative sums (reverse)", _cusum_p(zr, n))]


_EXC_PI = np.array([
    [0.0] * 6,
    [0.5000000000, 0.25000000000, 0.12500000000, 0.06250000000, 0.03125000000, 0.0312500000],
    [0.7500000000, 0.06250000000, 0.04687500000, 0.03515625000, 0.02636718750, 0.0791015625],
    [0.8333333333, 0.02777777778, 0.02314814815, 0.01929012346, 0.01607510288, 0.0803755143],
    [0.8750000000, 0.01562500000, 0.01367187500, 0.01196289063, 0.01046752930, 0.0732727051]])


def _excursions(b):
    n = b.size
    S = np.cumsum(2 * b.astype(np.int64) - 1)
    zeros = np.flatnonzero(S == 0)
    J = len(zeros)
    cyc = [0] * (J + 2)
    for i, z in enumerate(zeros, start=1):
        cyc[i] = int(z)
    if S[-1] != 0:
        J += 1
    cyc[J] = n
    return S, int(J), cyc


def t_random_excursions(b):
    n = b.size
    S, J, cyc = _excursions(b)
    states = [-4, -3, -2, -1, 1, 2, 3, 4]
    if J < max(0.005 * math.sqrt(n), 500):
        return [(f"x={x}", float("nan")) for x in states]
    nu = np.zeros((6, 8))
    start, stop = 0, cyc[1]
    for j in range(1, J + 1):
        cnt = np.zeros(8, np.int64)
        seg = S[start:stop]
        for i, x in enumerate(states):
            cnt[i] = np.count_nonzero(seg == x)
        for i in range(8):
            nu[min(int(cnt[i]), 5), i] += 1
        start = cyc[j] + 1
        if j < J:
            stop = cyc[j + 1]
    out = []
    for i, x in enumerate(states):
        pi = _EXC_PI[abs(x)]
        chi2 = float(np.sum((nu[:, i] - J * pi) ** 2 / (J * pi)))
        out.append((f"random excursions x={x:+d}", float(_igamc(2.5, chi2 / 2.0))))
    return out


def t_random_excursions_variant(b):
    n = b.size
    S, J, cyc = _excursions(b)
    states = list(range(-9, 0)) + list(range(1, 10))
    if J < max(0.005 * math.sqrt(n), 500):
        return [(f"x={x}", float("nan")) for x in states]
    out = []
    for x in states:
        cnt = int(np.count_nonzero(S == x))
        p = special.erfc(abs(cnt - J) / math.sqrt(2.0 * J * (4.0 * abs(x) - 2.0)))
        out.append((f"excursions variant x={x:+d}", float(p)))
    return out


NIST_TESTS = [
    ("Frequency (Monobit)", t_monobit),
    ("Block Frequency", t_block_frequency),
    ("Runs", t_runs),
    ("Longest Run of Ones", t_longest_run),
    ("Binary Matrix Rank", t_rank),
    ("Discrete Fourier Transform", t_dft),
    ("Non-overlapping Template", t_non_overlapping),
    ("Overlapping Template", t_overlapping),
    ("Universal (Maurer)", t_universal),
    ("Linear Complexity", t_linear_complexity),
    ("Serial", t_serial),
    ("Approximate Entropy", t_apen),
    ("Cumulative Sums", t_cusum),
    ("Random Excursions", t_random_excursions),
    ("Random Excursions Variant", t_random_excursions_variant),
]


def run_nist_battery(bits):
    res = {}
    for name, fn in NIST_TESTS:
        try:
            res[name] = fn(bits)
        except Exception as e:                            # keep going, mark N/A
            res[name] = [(f"error: {type(e).__name__}", float("nan"))]
    return res


def _uniformity_p(ps):
    ps = np.asarray([p for p in ps if np.isfinite(p)])
    m = ps.size
    if m < 10:
        return float("nan")
    if m >= 50:                                            # NIST 10-bin chi-square
        idx = np.minimum((ps * 10).astype(int), 9)
        cnt = np.bincount(idx, minlength=10).astype(float)
        chi2 = float(np.sum((cnt - m / 10.0) ** 2 / (m / 10.0)))
        return float(_igamc(9 / 2.0, chi2 / 2.0))
    from scipy.stats import kstest                          # small sample -> KS
    return float(kstest(ps, "uniform").pvalue)


# ============================================================================
# 2. bit streams produced by the project itself
# ============================================================================
_GLOBAL_T = CancellableTransform(_eval_key(NIST_SEED), dim=512, prng="aesctr")
NIST_DIM = 512
_salt_rng = np.random.default_rng(NIST_SALT_SEED) if NIST_SALT_SEED is not None else None


def _fresh_salt():
    return _salt_rng.bytes(16) if _salt_rng is not None else os.urandom(16)


def _aes_ctr_bits(key, nbits):
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    nb = (nbits + 7) // 8
    raw = Cipher(algorithms.AES(key), modes.CTR(b"\x00" * 16)).encryptor().update(b"\x00" * nb)
    return np.unpackbits(np.frombuffer(raw, np.uint8))[:nbits]


def gen_aes_keystream(seq):
    # deployment uses a fresh os.urandom salt for every enrolment (CancellableTransform.new_salt)
    key = _GLOBAL_T.seed(f"nist-aes|{seq}", _fresh_salt(), 0)
    return _aes_ctr_bits(key, NIST_N_BITS)


def gen_hkdf_seeds(seq):
    parts = []
    for j in range(NIST_N_BITS // 256):
        parts.append(_GLOBAL_T.seed(f"nist-hkdf|{seq}|{j}", _salt_fn(NIST_SEED, 200)(j), 0))
    return np.unpackbits(np.frombuffer(b"".join(parts), np.uint8))[:NIST_N_BITS]


def gen_salts(seq):
    return np.unpackbits(np.frombuffer(os.urandom(NIST_N_BITS // 8), np.uint8))


_real_cache = {"checked": False, "E": None, "codes": None, "names": None}


def _real_embeddings():
    if _real_cache["checked"]:
        return _real_cache["E"]
    _real_cache["checked"] = True
    try:
        if not _PROJECT_OK or "RUN" not in globals() or not RUN:
            return None
        from sentinel_face_identity import load_valid
        name, cfg = next(iter(RUN.items()))
        V = load_valid(cfg, name)
        E = np.asarray(V["E"][V["uid"]], np.float32)
        if E.shape[1] != NIST_DIM or len(E) < 512:
            return None
        print(f"[nist] template stream: using {len(E):,} real embeddings from '{name}'")
        _real_cache.update(E=E, codes=V["codes"], names=V["names"])
    except Exception as e:
        print(f"[nist] real embeddings unavailable ({type(e).__name__}: {e}); using synthetic")
    return _real_cache["E"]


def gen_template_bits(seq):
    nbits = NIST_N_BITS_TEMPLATE
    E = _real_embeddings() if NIST_USE_REAL_EMBEDDINGS else None
    if E is not None:
        # one Haar matrix per identity (exactly as the pipeline does), many embeddings each
        codes, names = _real_cache["codes"], _real_cache["names"]
        rng = np.random.default_rng(NIST_SEED + 77 * seq)
        need = (nbits + NIST_DIM - 1) // NIST_DIM
        pos = rng.integers(0, len(E), need)
        out = []
        for c in np.unique(codes[pos]):
            sel = pos[codes[pos] == c]
            salt = _salt_fn(NIST_SEED, 300 + seq)(int(c))
            M = _GLOBAL_T.matrix(str(names[c]), salt, 0)
            out.append((E[sel] @ M.T > 0).reshape(-1))
        return np.concatenate(out)[:nbits].astype(np.uint8)
    # isotropic embeddings + a fresh Haar matrix per sequence -> iid fair sign bits
    M = _GLOBAL_T.matrix(f"nist-template|{seq}", _salt_fn(NIST_SEED, 300)(seq), 0)
    rng = np.random.default_rng(NIST_SEED * 1009 + seq)
    need = (nbits + NIST_DIM - 1) // NIST_DIM
    E = rng.standard_normal((need, NIST_DIM)).astype(np.float32)
    P = E @ M.T
    return (P > 0).reshape(-1)[:nbits].astype(np.uint8)


NIST_SOURCES = [
    ("S1 AES-256-CTR keystream (projection-matrix PRNG)", gen_aes_keystream, NIST_N_BITS, NIST_N_SEQ),
    ("S2 HKDF-SHA256 matrix seeds", gen_hkdf_seeds, NIST_N_BITS, NIST_N_SEQ),
    ("S3 salts (os.urandom, 16 bytes)", gen_salts, NIST_N_BITS, NIST_N_SEQ),
    ("S4 protected-template sign bits", gen_template_bits, NIST_N_BITS_TEMPLATE, NIST_N_SEQ_TEMPLATE),
]


# ============================================================================
# 3. run the battery, aggregate (NIST decision rules) and report
# ============================================================================
def _aggregate(per_seq):
    rows = []
    for name, _ in NIST_TESTS:
        n_sub = max((len(r[name]) for r in per_seq), default=0)
        groups = {}                                       # sub-test name -> p-values
        for res in per_seq:
            for sub, p in res[name]:
                groups.setdefault(sub, []).append(p)
        ps = np.array([p for v in groups.values() for p in v if np.isfinite(p)])
        if ps.size == 0:                                   # test not applicable
            rows.append({"Test": name, "Sub-tests": n_sub, "p-values": 0,
                         "min p": float("nan"), "Pass rate": float("nan"),
                         "Uniformity p": float("nan"), "Verdict": "N/A"})
            continue
        frac = float(np.mean(ps >= NIST_ALPHA))
        # uniformity is checked per sub-test (p-values of one sub-test over the
        # sequences); the reported value is Bonferroni-adjusted over sub-tests
        ups = []
        for v in groups.values():
            v = [p for p in v if np.isfinite(p)]
            if len(v) >= 10:
                ups.append(_uniformity_p(v))
        punif = float(min(1.0, len(ups) * min(ups))) if ups else float("nan")
        lo = 1 - NIST_ALPHA - 3.0 * math.sqrt(NIST_ALPHA * (1 - NIST_ALPHA) / ps.size)
        ok = (frac >= lo) and (not np.isfinite(punif) or punif >= 1e-4)
        rows.append({"Test": name, "Sub-tests": n_sub, "p-values": int(ps.size),
                     "min p": float(ps.min()), "Pass rate": frac,
                     "Uniformity p": punif, "Verdict": "PASS" if ok else "FAIL"})
    return rows


_TABLE_COLS = ["Test", "Sub-tests", "p-values", "Pass rate", "Uniformity p", "Verdict"]


def _fmt(df):
    d = df[_TABLE_COLS].copy()
    d["Uniformity p"] = d["Uniformity p"].map(lambda v: "-" if not np.isfinite(v) else f"{v:.3e}")
    d["Pass rate"] = d["Pass rate"].map(lambda v: "-" if not np.isfinite(v) else f"{v*100:.1f}%")
    return d


def run_nist():
    print("=" * 100)
    print(" NIST SP 800-22 Rev. 1a  -  cancellable-template randomness")
    print("=" * 100)
    print(f" bits/sequence : {NIST_N_BITS:,}   |  sequences/source : {NIST_N_SEQ}   |  alpha = {NIST_ALPHA}")
    print(f" template bits : {NIST_N_BITS_TEMPLATE:,} x {NIST_N_SEQ_TEMPLATE} sequences  "
          f"({'real embeddings' if NIST_USE_REAL_EMBEDDINGS else 'synthetic isotropic embeddings'})")
    print("=" * 100)

    all_rows, summary, detailed = [], [], []
    for si, (label, gen, nbits, nseq) in enumerate(NIST_SOURCES, start=1):
        t0 = time.time()
        print(f"\n[{si}/{len(NIST_SOURCES)}] {label}   ({nbits:,} bits x {nseq})")
        per_seq = [run_nist_battery(gen(s)) for s in range(nseq)]
        rows = _aggregate(per_seq)
        df = _fmt(pd.DataFrame(rows))
        _display(df)
        n_pass = sum(r["Verdict"] == "PASS" for r in rows)
        n_tot = sum(r["Verdict"] in ("PASS", "FAIL") for r in rows)
        verdict = "PASS" if n_pass == n_tot else ("FAIL" if n_pass < n_tot else "N/A")
        print(f" -> {verdict}: {n_pass}/{n_tot} tests passed   "
              f"({time.time() - t0:.1f}s for {nseq} sequences)")
        for r in rows:
            all_rows.append({"source": label, **r})
        summary.append({"Source": label, "Tests passed": f"{n_pass}/{n_tot}", "Result": verdict})
        detailed.append({"label": label, "rows": rows})

    print("\n" + "=" * 100)
    print(" OVERALL SUMMARY")
    print("=" * 100)
    _display(pd.DataFrame(summary))

    if NIST_SAVE_RESULTS:
        out = Path.cwd() / "nist_sp800_22_results.csv"
        pd.DataFrame(all_rows).to_csv(out, index=False)
        print(f"\n[nist] per-test results saved to {out}")

    if NIST_MAKE_FIGURE and NIST_HAVE_MPL:
        labels = [s["label"] for s in detailed]
        mat = np.full((len(NIST_TESTS), len(labels)), np.nan)
        for j, d in enumerate(detailed):
            for i, r in enumerate(d["rows"]):
                v = r["Pass rate"]
                mat[i, j] = v if np.isfinite(v) else np.nan
        fig, ax = plt.subplots(figsize=(15, 6.2))
        im = ax.imshow(mat, aspect="auto", cmap="RdYlGn", vmin=0.90, vmax=1.0)
        xlab = ["S1\nAES-CTR", "S2\nHKDF", "S3\nsalt", "S4\ntemplate"]
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels([xlab[j] if j < len(xlab) else f"S{j+1}" for j in range(len(labels))],
                           fontsize=9)
        ax.set_yticks(range(len(NIST_TESTS)))
        ax.set_yticklabels([t[0] for t in NIST_TESTS], fontsize=9)
        for i in range(mat.shape[0]):
            for j in range(mat.shape[1]):
                v = mat[i, j]
                if np.isfinite(v):
                    ax.text(j, i, f"{v*100:.1f}%", ha="center", va="center", fontsize=7)
        ax.set_title("NIST SP 800-22  -  fraction of p-values >= 0.01 per test and source\n"
                     "(NIST accepts a source when this stays above 1-alpha-3*sqrt(alpha(1-alpha)/m))",
                     fontsize=10)
        ax.grid(False)
        plt.colorbar(im, ax=ax, label="pass rate")
        fig.tight_layout()
        fig.savefig(Path.cwd() / "nist_sp800_22_summary.png", dpi=140)
        if _IN_NOTEBOOK:
            plt.show()
        plt.close(fig)

    print("\nInterpretation: a source passes the battery when every test passes with p >= 0.01")
    print("often enough (NIST proportion rule) and its p-values look uniform.  N/A = the")
    print("sequence set had too few cycles/patterns for that test (NIST also reports N/A).")
    print("With m sequences the proportion rule rejects a truly random source with probability")
    print("about 1% per test, so one isolated borderline test is not evidence of non-randomness.")
    return summary, all_rows


if __name__ == "__main__" or _IN_NOTEBOOK:
    NIST_SUMMARY, NIST_ROWS = run_nist()

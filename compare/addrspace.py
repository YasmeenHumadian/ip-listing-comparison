"""Address-space helpers for Part A: reserved ranges, random never-listed addresses, features, predicted-list size.

Addresses are plain integers 0 .. 2**32-1 (a.b.c.d = a*2**24 + b*2**16 + c*2**8 + d)."""
import numpy as np

# Ranges that are not routable unicast (RFC 6890 and friends). Random "benign" addresses are never drawn from them.
RESERVED = [
    ("0.0.0.0", 8), ("10.0.0.0", 8), ("100.64.0.0", 10), ("127.0.0.0", 8), ("169.254.0.0", 16),
    ("172.16.0.0", 12), ("192.0.0.0", 24), ("192.0.2.0", 24), ("192.88.99.0", 24), ("192.168.0.0", 16),
    ("198.18.0.0", 15), ("198.51.100.0", 24), ("203.0.113.0", 24), ("224.0.0.0", 4), ("240.0.0.0", 4),
]
LOW, HIGH = 1 << 24, 224 << 24            # 1.0.0.0 up to 223.255.255.255


def to_int(text):
    a, b, c, d = (int(x) for x in text.split("."))
    return (a << 24) | (b << 16) | (c << 8) | d


def reserved_ranges():
    out = []
    for net, bits in RESERVED:
        lo = to_int(net)
        out.append((lo, lo + (1 << (32 - bits)) - 1))
    return out


def is_reserved(ips):
    ips = np.asarray(ips, dtype=np.int64)
    bad = (ips < LOW) | (ips >= HIGH)
    for lo, hi in reserved_ranges():
        bad |= (ips >= lo) & (ips <= hi)
    return bad


def in_sorted(values, sorted_array):
    """Boolean: is each value present in the sorted array."""
    values = np.asarray(values)
    i = np.searchsorted(sorted_array, values)
    i[i == len(sorted_array)] = len(sorted_array) - 1
    return sorted_array[i] == values


def random_never_listed(n, ever_sorted, rng, avoid=None):
    """n distinct random routable addresses that were never listed on any day of the window.

    ever_sorted: every address listed at least once (sorted). avoid: further addresses to leave out (for example
    the training negatives when drawing test negatives)."""
    got = np.empty(0, dtype=np.int64)
    avoid_sorted = None if avoid is None else np.unique(np.asarray(avoid, dtype=np.int64))
    while len(got) < n:
        cand = rng.integers(LOW, HIGH, size=int((n - len(got)) * 1.3) + 1000, dtype=np.int64)
        cand = cand[~is_reserved(cand)]
        cand = cand[~in_sorted(cand, ever_sorted.astype(np.int64))]
        if avoid_sorted is not None and len(avoid_sorted):
            cand = cand[~in_sorted(cand, avoid_sorted)]
        got = np.unique(np.concatenate([got, cand]))
    rng.shuffle(got)
    return got[:n]


# ------------------------------------------------------------------ features
def octets(ips):
    ips = np.asarray(ips, dtype=np.int64)
    return (ips >> 24) & 255, (ips >> 16) & 255, (ips >> 8) & 255, ips & 255


def _csr(cols, n_rows, n_cols):
    from scipy import sparse
    per = cols.shape[1]
    indptr = np.arange(0, n_rows * per + 1, per)
    return sparse.csr_matrix((np.ones(n_rows * per, dtype=np.float32), cols.ravel(), indptr), shape=(n_rows, n_cols))


def octet_features(ips):
    """768 one-hot features from the three most significant octets (the length P07 reports for Octet)."""
    o1, o2, o3, _ = octets(ips)
    return _csr(np.stack([o1, 256 + o2, 512 + o3], axis=1), len(o1), 768)


def ex_octet_features(ips):
    """1,280 features: the 768 above plus 2 x 256 indicators for octet pairs (o1,o2) and (o2,o3), hashed to 256 each.

    P07 gives the length (1,280) but not the construction, so the pair hashing is our assumption."""
    o1, o2, o3, _ = octets(ips)
    return _csr(np.stack([o1, 256 + o2, 512 + o3, 768 + (o1 * 31 + o2) % 256, 1024 + (o2 * 31 + o3) % 256], axis=1),
                len(o1), 1280)


def bit_features(ips):
    """32 binary features, one per bit of the address (Kanazawa et al.'s bit-string features)."""
    ips = np.asarray(ips, dtype=np.int64)
    bits = ((ips[:, None] >> np.arange(31, -1, -1)[None, :]) & 1).astype(np.float32)
    from scipy import sparse
    return sparse.csr_matrix(bits)


def ip_class(ips):
    """0, 1, 2 for class A (1-126), B (128-191), C (192-223); -1 for anything else."""
    o1 = np.asarray(ips, dtype=np.int64) >> 24
    c = np.full(len(o1), -1)
    c[(o1 >= 1) & (o1 <= 126)] = 0
    c[(o1 >= 128) & (o1 <= 191)] = 1
    c[(o1 >= 192) & (o1 <= 223)] = 2
    return c


CLASS_RANGES = {0: (1, 126), 1: (128, 191), 2: (192, 223)}


# ------------------------------------------------------------------ predicted-list size
def size_octet(coef, intercept, extended=False):
    """Addresses a linear Octet or Ex-Octet SVM calls malicious: counted over every /24 times 256.

    These models only see the first three octets, so every address in a /24 gets the same answer."""
    a, b, c = coef[:256], coef[256:512], coef[512:768]
    total = 0
    for o1 in range(256):
        d = intercept + a[o1] + b[:, None] + c[None, :]            # (o2, o3)
        if extended:
            o2 = np.arange(256)
            d = d + coef[768 + (o1 * 31 + o2) % 256][:, None] + coef[1024 + (o2[:, None] * 31 + o2[None, :]) % 256]
        total += int((d > 0).sum())
    return total * 256


def size_bits(models):
    """Addresses the three bit-string SVMs (one per class) call malicious, counted exactly over each class's range.

    models: {class: (coef (32,), intercept)}. Addresses outside classes A-C are not predicted malicious."""
    total = 0
    for k, (coef, intercept) in models.items():
        lo, hi = CLASS_RANGES[k]
        vals = np.arange(256)
        bit = lambda v, j: (v >> (7 - j)) & 1                     # bit j (0 = most significant) of an octet
        w = lambda o, first: sum(coef[first + j] * bit(o, j) for j in range(8))
        low = np.sort(w(vals, 24))                                # contribution of the last octet, 256 values
        w2, w3 = w(vals, 8), w(vals, 16)
        for o1 in range(lo, hi + 1):
            s = intercept + w(np.array([o1]), 0)[0] + w2[:, None] + w3[None, :]      # (o2, o3)
            # last-octet values v with s + low[v] > 0
            total += int((256 - np.searchsorted(low, -s.ravel(), side="right")).sum())
    return total

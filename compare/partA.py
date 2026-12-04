"""Part A: P07's address-prediction methods and P11's history baselines, run on our daily lists.

Protocol taken from P07 (p.4): train on the addresses listed in 7 days, test on the next 3 days, three rolling
iterations (train 10-16 March -> test 17-19; 13-19 -> 20-22; 16-22 -> 23-25), repeated for March 2023, 2024 and 2025.
Benign addresses are random routable IPv4 addresses never listed on any day of the window (P07 also used reverse-DNS
names of popular sites, which we do not have). Positives and negatives are balanced in training and in testing.

Two test sets per run: 'all' = every address listed in the test days (what P07's cross-validation set looks like),
'new' = the listed addresses that were not listed in the 7 training days (the zero-day case).

Writes outputs/partA_runs.csv (every run) and outputs/partA_summary.csv (means)."""
import csv
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from compare import addrspace as A
from compare import config, partB
from compare.episodes import load_episodes

ITERATIONS = [((10, 16), (17, 19)), ((13, 19), (20, 22)), ((16, 22), (23, 25))]
YEARS = (2023, 2024, 2025)
RULE_N = (1, 2, 3, 5, 7, 10, 15, 25, 50)
THRESHOLDS = tuple(round(x, 1) for x in np.arange(0.1, 1.01, 0.1))
HALF_LIFE = 30.0
RBF_SUBSAMPLE = 10_000
GMM_UNITS = float(1 << 24)           # GMMs are fitted on address / 2**24, so the space runs 0..256
GMM_REG_COVAR = 1e-10                # a component cannot be narrower than about 128 addresses; P07 does not state it


# ------------------------------------------------------------------ data for one run
def run_days(year, it):
    (ta, tb), (sa, sb) = ITERATIONS[it]
    d = lambda day: partB.day(f"{year}-03-{day:02d}")
    return d(ta), d(tb), d(sa), d(sb)


def listed_between(t, a, b):
    """Distinct addresses with a listed day inside days a..b."""
    m = (t["start"] <= b) & (t["end"] >= a)
    return np.unique(t["ip"][m]).astype(np.int64)


def last_listed(t, train_end, first_day=None):
    """For each address listed on or before train_end (and, if first_day is given, on or after it): its last listed day
    up to train_end. Needs the table sorted by address, which build_episodes guarantees."""
    m = t["start"] <= train_end
    if first_day is not None:
        m &= t["end"] >= first_day
    ip = t["ip"][m].astype(np.int64)
    last = np.minimum(t["end"][m].astype(np.int64), train_end)
    if len(ip) == 0:
        return ip, last
    starts = np.flatnonzero(np.r_[True, ip[1:] != ip[:-1]])
    return ip[starts], np.maximum.reduceat(last, starts)


def check_split(train_pos, train_neg, test_pos_all, test_pos_new, test_neg, ever):
    """Leakage checks; raises AssertionError. 'ever' is the sorted array of every address listed on any day."""
    assert len(train_neg) == len(train_pos) and len(test_neg) == len(test_pos_all)
    for name, arr in (("train_neg", train_neg), ("test_neg", test_neg)):
        assert not A.in_sorted(arr, ever.astype(np.int64)).any(), f"{name} contains a listed address"
        assert not A.is_reserved(arr).any(), f"{name} contains a reserved address"
        assert len(np.unique(arr)) == len(arr), f"{name} has duplicates"
    assert not np.intersect1d(train_neg, test_neg).size, "train and test negatives overlap"
    assert not np.intersect1d(train_pos, test_pos_new).size, "a 'new' test address was in training"
    assert np.isin(test_pos_new, test_pos_all).all()


# ------------------------------------------------------------------ metrics
def metrics(y_true, y_pred):
    y_true, y_pred = np.asarray(y_true, bool), np.asarray(y_pred, bool)
    tp, fp = int((y_true & y_pred).sum()), int((~y_true & y_pred).sum())
    fn, tn = int((y_true & ~y_pred).sum()), int((~y_true & ~y_pred).sum())
    div = lambda a, b: a / b if b else 0.0
    p1, r1 = div(tp, tp + fp), div(tp, tp + fn)
    p0, r0 = div(tn, tn + fn), div(tn, tn + fp)
    f1 = lambda p, r: div(2 * p * r, p + r)
    n1, n0, n = tp + fn, tn + fp, tp + fp + fn + tn
    return dict(
        tp=tp, fp=fp, tn=tn, fn=fn, accuracy=div(tp + tn, n),
        precision=div(n1 * p1 + n0 * p0, n), recall=div(n1 * r1 + n0 * r0, n),
        f1=div(n1 * f1(p1, r1) + n0 * f1(p0, r0), n),                 # support-weighted, as scikit-learn's 'weighted'
        precision_pos=p1, recall_pos=r1, f1_pos=f1(p1, r1))


# ------------------------------------------------------------------ methods
def rule_blocklist(train_pos, n):
    """P07's baseline: block a /24 once it holds at least n listed training addresses."""
    prefixes, counts = np.unique(train_pos >> 8, return_counts=True)
    blocked = prefixes[counts >= n]
    return blocked, len(blocked) * 256


def rule_predict(blocked, ips):
    return A.in_sorted(np.asarray(ips) >> 8, blocked) if len(blocked) else np.zeros(len(ips), bool)


def fit_linear_octet(train_ips, y, extended):
    from sklearn.svm import LinearSVC
    feat = A.ex_octet_features if extended else A.octet_features
    clf = LinearSVC(C=1.0, max_iter=2000).fit(feat(train_ips), y)
    size = A.size_octet(clf.coef_[0], clf.intercept_[0], extended)
    return (lambda ips: clf.predict(feat(ips)).astype(bool)), size


def fit_linear_bits(train_ips, y):
    from sklearn.svm import LinearSVC
    cls = A.ip_class(train_ips)
    models = {}
    for k in (0, 1, 2):
        m = cls == k
        if len(np.unique(y[m])) < 2:                                   # one label only in this class: constant answer
            models[k] = (np.zeros(32), 1.0 if (len(np.unique(y[m])) and y[m][0]) else -1.0)
        else:
            c = LinearSVC(C=1.0, max_iter=2000).fit(A.bit_features(train_ips[m]), y[m])
            models[k] = (c.coef_[0], float(c.intercept_[0]))

    def predict(ips):
        ips = np.asarray(ips)
        out = np.zeros(len(ips), bool)
        c = A.ip_class(ips)
        for k, (coef, b) in models.items():
            m = c == k
            if m.any():
                out[m] = (A.bit_features(ips[m]) @ coef + b) > 0
        return out
    return predict, A.size_bits(models)


def fit_rbf(train_ips, y, test_ips, rng, kind):
    """RBF-kernel check on a subsample (the kernel is not stated in P07). Returns predictions for test_ips."""
    from sklearn.svm import SVC
    n = len(train_ips)
    pick = rng.choice(n, size=min(RBF_SUBSAMPLE, n), replace=False)
    tr, ytr = train_ips[pick], y[pick]
    if kind == "octet":
        clf = SVC(kernel="rbf", C=1.0, gamma="scale").fit(A.octet_features(tr), ytr)
        return clf.predict(A.octet_features(test_ips)).astype(bool)
    out = np.zeros(len(test_ips), bool)
    ctr, cte = A.ip_class(tr), A.ip_class(test_ips)
    for k in (0, 1, 2):
        m, mt = ctr == k, cte == k
        if not mt.any():
            continue
        if len(np.unique(ytr[m])) < 2:
            out[mt] = bool(ytr[m][0]) if m.any() else False
            continue
        clf = SVC(kernel="rbf", C=1.0, gamma="scale").fit(A.bit_features(tr[m]), ytr[m])
        out[mt] = clf.predict(A.bit_features(test_ips[mt])).astype(bool)
    return out


def fit_gmm(train_pos, k, seed):
    from sklearn.mixture import GaussianMixture
    x = (train_pos.astype(np.float64) / GMM_UNITS)[:, None]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        g = GaussianMixture(k, covariance_type="full", reg_covar=GMM_REG_COVAR, random_state=seed, max_iter=100).fit(x)
    return g


def gmm_pdf(g, ips):
    return np.exp(g.score_samples((np.asarray(ips, dtype=np.float64) / GMM_UNITS)[:, None]))


def gmm_alpha(g, train_pos):
    """P07's equation (1): the mean of the density over the training addresses."""
    return float(gmm_pdf(g, train_pos).mean())


def gmm_size(g, alpha):
    """Addresses whose density exceeds alpha, counted on the /24 grid (the density at the middle of each /24) times 256.

    The density is a sum of K terms, so it can only exceed alpha where one term exceeds alpha / K; that gives a short
    list of candidate /24s and the density is evaluated exactly there."""
    w, mu = g.weights_, g.means_.ravel()
    sd = np.sqrt(g.covariances_.ravel())
    k = len(w)
    ratio = w / (sd * np.sqrt(2 * np.pi)) * k / alpha
    ok = ratio > 1
    if not ok.any():
        return 0
    half = sd[ok] * np.sqrt(2 * np.log(ratio[ok]))
    n24 = 1 << 24
    lo = np.clip(np.floor((mu[ok] - half) * 65536), 0, n24 - 1).astype(np.int64)
    hi = np.clip(np.ceil((mu[ok] + half) * 65536), 0, n24 - 1).astype(np.int64)
    diff = np.zeros(n24 + 1, dtype=np.int32)
    np.add.at(diff, lo, 1)
    np.add.at(diff, hi + 1, -1)
    cand = np.flatnonzero(np.cumsum(diff[:n24]) > 0)
    count = 0
    for i in range(0, len(cand), 500_000):
        mid = cand[i:i + 500_000] * 256 + 128
        count += int((gmm_pdf(g, mid) > alpha).sum())
    return count * 256


def aic_curve(train_pos, ks, seed):
    x = (train_pos.astype(np.float64) / GMM_UNITS)[:, None]
    from sklearn.mixture import GaussianMixture
    out = []
    for k in ks:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            g = GaussianMixture(k, covariance_type="full", reg_covar=GMM_REG_COVAR, random_state=seed, max_iter=100).fit(x)
        out.append((k, float(g.aic(x))))
    return out


# ------------------------------------------------------------------ one run
def one_run(args):
    year, it = args
    t, _ = load_episodes(config.DERIVED / "episodes_g0.npz")
    ta, tb, sa, sb = run_days(year, it)
    seed = year * 100 + it
    rng = np.random.default_rng(seed)
    ever = np.unique(t["ip"]).astype(np.int64)

    train_pos = listed_between(t, ta, tb)
    test_all = listed_between(t, sa, sb)
    test_new = np.setdiff1d(test_all, train_pos)
    train_neg = A.random_never_listed(len(train_pos), ever, rng)
    test_neg = A.random_never_listed(len(test_all), ever, rng, avoid=train_neg)
    check_split(train_pos, train_neg, test_all, test_new, test_neg, ever)

    x_train = np.concatenate([train_pos, train_neg])
    y_train = np.r_[np.ones(len(train_pos), bool), np.zeros(len(train_neg), bool)]
    is_new = np.isin(test_all, test_new)
    new_neg = test_neg[:len(test_new)]
    sets = {"all": (test_all, test_neg), "new": (test_all[is_new], new_neg)}
    x_test = {s: np.concatenate([p, n]) for s, (p, n) in sets.items()}
    y_test = {s: np.r_[np.ones(len(p), bool), np.zeros(len(n), bool)] for s, (p, n) in sets.items()}

    rows = []

    def record(method, params, preds, size):
        for s in sets:
            r = metrics(y_test[s], preds[s])
            rows.append(dict(window=year, iteration=it + 1, test_set=s, method=method, params=params,
                             predicted_list_size=size, n_train_pos=len(train_pos), n_test_pos=len(sets[s][0]), **r))

    def by_function(fn):
        return {s: fn(x_test[s]) for s in sets}

    # support vector machines (linear)
    for name, extended in (("Octet-SVM", False), ("Ex-Octet-SVM", True)):
        fn, size = fit_linear_octet(x_train, y_train, extended)
        record(name, "linear", by_function(fn), size)
    fn, size = fit_linear_bits(x_train, y_train)
    record("Bits-SVM (A/B/C)", "linear", by_function(fn), size)

    # kernel check on a subsample (metrics only; the predicted-list size is not computed for RBF)
    for name, kind in (("Octet-SVM", "octet"), ("Bits-SVM (A/B/C)", "bits")):
        preds = {s: fit_rbf(x_train, y_train, x_test[s], np.random.default_rng(seed + 7), kind) for s in sets}
        record(name, f"rbf, {RBF_SUBSAMPLE:,} training addresses", preds, "")

    # density estimates
    for k in (50, 150):
        g = fit_gmm(train_pos, k, seed)
        alpha = gmm_alpha(g, train_pos)
        record(f"GMM-{k}", "alpha = mean density over training addresses",
               by_function(lambda ips: gmm_pdf(g, ips) > alpha), gmm_size(g, alpha))

    # prefix rule
    for n in RULE_N:
        blocked, size = rule_blocklist(train_pos, n)
        record("Rule BL", f"/24 with at least {n} listed", by_function(lambda ips: rule_predict(blocked, ips)), size)

    # history baselines (P11): any past listing, and relevance 2^-(days since removal / 30)
    for label, first_day in (("full history to train end", None), ("7-day slice", ta)):
        ips_h, last = last_listed(t, tb, first_day)
        record("Historical", label, by_function(lambda ips: A.in_sorted(ips, ips_h)), len(ips_h))
        score = 2.0 ** (-(tb - last) / HALF_LIFE)
        for thr in THRESHOLDS:
            keep = ips_h[score >= thr - 1e-12]
            record("Relevance decay", f"{label}, threshold {thr}", by_function(lambda ips: A.in_sorted(ips, keep)), len(keep))
    return rows


# ------------------------------------------------------------------ driver
def summarise(rows):
    keys = ("accuracy", "precision", "recall", "f1", "precision_pos", "recall_pos", "f1_pos")
    groups = {}
    for r in rows:
        groups.setdefault((r["method"], r["params"], r["test_set"]), []).append(r)
    out = []
    for (method, params, ts), rs in groups.items():
        for window in list(YEARS) + ["all 9 runs"]:
            sel = [r for r in rs if window == "all 9 runs" or r["window"] == window]
            row = dict(method=method, params=params, test_set=ts, window=window, runs=len(sel))
            for k in keys:
                row[k] = round(float(np.mean([r[k] for r in sel])), 4)
            sizes = [r["predicted_list_size"] for r in sel if r["predicted_list_size"] != ""]
            row["predicted_list_size_mean"] = int(round(np.mean(sizes))) if sizes else ""
            row["mean_train_positives"] = int(round(np.mean([r["n_train_pos"] for r in sel])))
            row["mean_test_positives"] = int(round(np.mean([r["n_test_pos"] for r in sel])))
            out.append(row)
    return out


def write(rows, name):
    cols = list(rows[0])
    with open(config.OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def main(jobs=None, processes=2):
    jobs = jobs or [(y, i) for y in YEARS for i in range(3)]
    config.OUT.mkdir(exist_ok=True)
    rows = []
    with ProcessPoolExecutor(max_workers=processes) as ex:
        for done, res in enumerate(ex.map(one_run, jobs), 1):
            rows.extend(res)
            print(f"finished {done}/{len(jobs)}: {jobs[done - 1]}", flush=True)
    write(rows, "partA_runs.csv")
    write(summarise(rows), "partA_summary.csv")
    t, _ = load_episodes(config.DERIVED / "episodes_g0.npz")
    ta, tb, _, _ = run_days(2024, 0)
    curve = aic_curve(listed_between(t, ta, tb), (5, 10, 20, 35, 50, 75, 100, 150, 200), 2024 * 100)
    with open(config.OUT / "partA_aic.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["components", "aic", "run"])
        for k, a in curve:
            w.writerow([k, round(a, 1), "March 2024, iteration 1"])
    print("done")


if __name__ == "__main__":
    main(processes=int(sys.argv[1]) if len(sys.argv) > 1 else 2)

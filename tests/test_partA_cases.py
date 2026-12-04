"""Hand-checked cases for the Part A building blocks. Tiny made-up inputs only; no result comes from them."""
import numpy as np
import pytest

from compare import addrspace as A
from compare import partA as P


def ip(text):
    return A.to_int(text)


def test_reserved_ranges():
    for text in ("10.0.0.1", "192.168.1.1", "127.0.0.1", "224.0.0.1", "0.1.2.3", "172.31.255.255", "100.64.0.1"):
        assert A.is_reserved([ip(text)])[0], text
    for text in ("8.8.8.8", "1.0.0.0", "223.255.255.255", "172.32.0.1", "100.63.255.255"):
        assert not A.is_reserved([ip(text)])[0], text


def test_random_never_listed_respects_every_exclusion():
    rng = np.random.default_rng(0)
    ever = np.sort(np.array([ip("8.8.8.8"), ip("1.1.1.1")], dtype=np.int64))
    avoid = np.array([ip("9.9.9.9")])
    got = A.random_never_listed(5000, ever, rng, avoid=avoid)
    assert len(got) == 5000 == len(np.unique(got))
    assert not A.is_reserved(got).any()
    assert not np.isin(got, ever).any() and not np.isin(got, avoid).any()


def test_features():
    X = A.octet_features([ip("1.2.3.4")])
    assert X.shape == (1, 768) and sorted(X.indices.tolist()) == [1, 258, 515]
    Xe = A.ex_octet_features([ip("1.2.3.4")])
    assert Xe.shape == (1, 1280) and Xe.nnz == 5
    B = A.bit_features([ip("128.0.0.1")]).toarray()[0]
    assert B.shape == (32,) and B[0] == 1 and B[31] == 1 and B.sum() == 2


def test_ip_class():
    assert A.ip_class([ip("10.0.0.1"), ip("127.0.0.1"), ip("130.0.0.1"), ip("200.0.0.1"), ip("230.0.0.1")]).tolist() == [0, -1, 1, 2, -1]


def test_rule_blocklist_counts_per_24():
    train = np.array([ip("8.8.8.1"), ip("8.8.8.2"), ip("8.8.8.3"), ip("9.9.9.1")], dtype=np.int64)
    blocked, size = P.rule_blocklist(train, 1)
    assert size == 512 and P.rule_predict(blocked, [ip("8.8.8.200"), ip("9.9.9.99"), ip("9.9.10.1")]).tolist() == [True, True, False]
    assert P.rule_blocklist(train, 3)[1] == 256
    assert P.rule_blocklist(train, 4)[1] == 0


def test_last_listed_and_listed_between():
    t = {"ip": np.array([5, 5, 9], dtype=np.uint32), "start": np.array([0, 10, 3], dtype=np.uint16),
         "end": np.array([2, 12, 4], dtype=np.uint16)}
    ips, last = P.last_listed(t, 11)
    assert ips.tolist() == [5, 9] and last.tolist() == [11, 4]          # the open episode is cut at day 11
    ips, last = P.last_listed(t, 11, first_day=8)
    assert ips.tolist() == [5] and last.tolist() == [11]
    assert P.listed_between(t, 3, 3).tolist() == [9]
    assert P.listed_between(t, 5, 9).tolist() == []
    assert P.listed_between(t, 2, 3).tolist() == [5, 9]


def test_decay_score_formula():
    # an address last listed 7 days before the train end has relevance 2^(-7/30)
    assert 2.0 ** (-(11 - 4) / P.HALF_LIFE) == pytest.approx(0.8506, abs=1e-4)
    assert 2.0 ** (-(11 - 11) / P.HALF_LIFE) == 1.0


def test_metrics_by_hand():
    m = P.metrics([1, 1, 0, 0], [1, 0, 0, 0])          # tp 1, fn 1, tn 2, fp 0
    assert (m["tp"], m["fn"], m["tn"], m["fp"]) == (1, 1, 2, 0)
    assert m["accuracy"] == pytest.approx(0.75)
    assert m["precision_pos"] == 1.0 and m["recall_pos"] == pytest.approx(0.5) and m["f1_pos"] == pytest.approx(2 / 3)
    assert m["precision"] == pytest.approx((2 * 1 + 2 * 2 / 3) / 4)
    assert m["recall"] == pytest.approx(0.75)           # weighted recall equals accuracy
    assert m["f1"] == pytest.approx((2 * (2 / 3) + 2 * 0.8) / 4)


def test_size_octet_known_models():
    coef = np.zeros(768); coef[1] = 1.0                 # first octet equal to 1 scores +1
    assert A.size_octet(coef, -0.5) == 2 ** 24
    coef2 = np.zeros(1280); coef2[1] = 1.0
    assert A.size_octet(coef2, -0.5, extended=True) == 2 ** 24
    coef3 = np.zeros(768); coef3[256 + 7] = 1.0         # second octet equal to 7
    assert A.size_octet(coef3, -0.5) == 256 * 65536


def test_size_bits_known_models():
    zero = (np.zeros(32), -1.0)
    odd_first_octet = np.zeros(32); odd_first_octet[7] = 1.0       # last bit of the first octet
    assert A.size_bits({0: (odd_first_octet, -0.5), 1: zero, 2: zero}) == 63 * 2 ** 24      # odd values in 1..126
    odd_last_octet = np.zeros(32); odd_last_octet[31] = 1.0        # last bit of the fourth octet
    assert A.size_bits({0: (odd_last_octet, -0.5), 1: zero, 2: zero}) == 126 * 2 ** 24 // 2


def test_gmm_size_matches_brute_force():
    from sklearn.mixture import GaussianMixture
    rng = np.random.default_rng(3)
    pts = np.concatenate([rng.normal(8.5, 0.002, 2000), rng.normal(100.2, 0.004, 3000), rng.normal(180.0, 0.001, 1000)])
    ips = np.unique((pts * P.GMM_UNITS).astype(np.int64))
    g = P.fit_gmm(ips, 3, 1)
    alpha = P.gmm_alpha(g, ips)
    mids = np.arange(0, 2 ** 24, dtype=np.int64) * 256 + 128
    brute = sum(int((P.gmm_pdf(g, mids[i:i + 2_000_000]) > alpha).sum()) for i in range(0, len(mids), 2_000_000)) * 256
    assert P.gmm_size(g, alpha) == brute and brute > 0


def test_check_split_catches_leaks():
    ever = np.array([100, 200, 300], dtype=np.int64)
    ok = dict(train_pos=np.array([100]), train_neg=np.array([ip("8.8.8.8")]), test_pos_all=np.array([100, 200]),
              test_pos_new=np.array([200]), test_neg=np.array([ip("9.9.9.9"), ip("1.1.1.1")]), ever=ever)
    P.check_split(**ok)
    with pytest.raises(AssertionError):
        P.check_split(**{**ok, "test_neg": np.array([ip("9.9.9.9"), 300])})            # a listed address as a negative
    with pytest.raises(AssertionError):
        P.check_split(**{**ok, "test_neg": np.array([ip("8.8.8.8"), ip("9.9.9.9")])})   # overlaps the training negatives
    with pytest.raises(AssertionError):
        P.check_split(**{**ok, "test_pos_new": np.array([100])})                         # a 'new' address seen in training

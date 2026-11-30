"""Pure-NumPy statistical & manifold helpers (zero scipy/sklearn dependency).

Useful for raincloud plots, 2D contour manifolds, Kruskal-Wallis tests, and t-SNE
embeddings when scipy or scikit-learn is unavailable in the Python environment.
"""
import numpy as np


def kde_1d(samples, x_grid, bw_factor=1.0):
    """Silverman-rule 1D Gaussian KDE evaluated in chunks over x_grid."""
    arr = np.asarray(samples, dtype=float)
    arr = arr[np.isfinite(arr)]
    n = len(arr)
    std = np.std(arr, ddof=1)
    iqr = np.subtract(*np.percentile(arr, [75, 25]))
    sigma = min(std, iqr / 1.349) if iqr > 0 else std
    h = max(bw_factor * 0.9 * sigma * (n ** (-0.2)), 1e-6)
    out = np.zeros_like(x_grid, dtype=float)
    inv_norm = 1.0 / (n * h * np.sqrt(2.0 * np.pi))
    for i in range(0, n, 2000):
        diff = (x_grid[:, None] - arr[None, i:i + 2000]) / h
        out += np.exp(-0.5 * diff * diff).sum(axis=1)
    return out * inv_norm


def kde_2d(x, y, xg, yg, bw_factor=1.0):
    """Scott-rule 2D separable Gaussian KDE on grid (xg, yg) -> shape (len(yg), len(xg))."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = len(x)
    hx = max(bw_factor * np.std(x, ddof=1) * (n ** (-1.0 / 6.0)), 1e-6)
    hy = max(bw_factor * np.std(y, ddof=1) * (n ** (-1.0 / 6.0)), 1e-6)
    kx = np.exp(-0.5 * ((xg[:, None] - x[None, :]) / hx) ** 2)
    ky = np.exp(-0.5 * ((yg[:, None] - y[None, :]) / hy) ** 2)
    return (ky @ kx.T) / (n * 2.0 * np.pi * hx * hy)


def kruskal_wallis_3groups(g1, g2, g3):
    """Exact Kruskal-Wallis H for k=3 groups; exact chi2(df=2) p = exp(-H/2)."""
    groups = [np.asarray(g, dtype=float) for g in (g1, g2, g3)]
    all_vals = np.concatenate(groups)
    n = len(all_vals)
    order = np.argsort(all_vals)
    ranks = np.empty(n, dtype=float)
    ranks[order] = np.arange(1, n + 1, dtype=float)
    sv = all_vals[order]
    i = 0
    while i < n:
        j = i + 1
        while j < n and sv[j] == sv[i]:
            j += 1
        if j - i > 1:
            ranks[order[i:j]] = 0.5 * (i + 1 + j)
        i = j
    start, s_term = 0, 0.0
    for g in groups:
        ni = len(g)
        ri = ranks[start:start + ni].sum()
        s_term += (ri * ri) / ni
        start += ni
    H = (12.0 / (n * (n + 1))) * s_term - 3.0 * (n + 1)
    p_val = float(np.exp(-0.5 * max(H, 0.0)))
    return float(H), p_val


def tsne_2d(X, perplexity=35.0, n_iter=350, lr=150.0):
    """Exact van der Maaten & Hinton (2008) t-SNE initialized deterministically via PCA."""
    X = np.asarray(X, dtype=float)
    X = (X - X.mean(axis=0)) / (X.std(axis=0) + 1e-8)
    n = X.shape[0]
    sq = np.sum(X * X, axis=1)
    D = np.maximum(sq[:, None] + sq[None, :] - 2.0 * (X @ X.T), 0.0)
    P = np.zeros((n, n), dtype=float)
    target_h = np.log(perplexity)
    for i in range(n):
        lo, hi, beta = 1e-5, 1e4, 1.0
        di = D[i]
        for _ in range(30):
            pi = np.exp(-di * beta)
            pi[i] = 0.0
            pi /= pi.sum() + 1e-12
            h = -np.sum(pi * np.log(pi + 1e-12))
            if abs(h - target_h) < 1e-4:
                break
            if h > target_h:
                lo, beta = beta, 0.5 * (beta + hi) if hi < 1e4 else beta * 2.0
            else:
                hi, beta = beta, 0.5 * (beta + lo)
        P[i] = pi
    P = np.maximum((P + P.T) / (2.0 * n), 1e-12)
    u, s, _ = np.linalg.svd(X, full_matrices=False)
    Y = (u[:, :2] * s[:2]) / (np.std(u[:, :2] * s[:2]) + 1e-8) * 0.05
    dY = np.zeros_like(Y)
    for it in range(n_iter):
        exag = 4.0 if it < 80 else 1.0
        sy = np.sum(Y * Y, axis=1)
        num = 1.0 / (1.0 + np.maximum(sy[:, None] + sy[None, :] - 2.0 * (Y @ Y.T), 0.0))
        np.fill_diagonal(num, 0.0)
        Q = np.maximum(num / (num.sum() + 1e-12), 1e-12)
        PQ = (exag * P - Q) * num
        grad = 4.0 * (np.diag(PQ.sum(axis=1)) - PQ) @ Y
        dY = (0.5 if it < 120 else 0.8) * dY - lr * grad
        Y = Y + dY
        Y -= Y.mean(axis=0)
    return Y

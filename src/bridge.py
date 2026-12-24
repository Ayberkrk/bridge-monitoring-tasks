"""Finite element model of a simply supported span under ambient vibration.

All bridge values are assumed. They do not describe a real bridge.
"""
import numpy as np

L, NEL = 30.0, 60              # span (m), beam elements
MASS = 1.1e4                   # kg/m
F1 = 3.5                       # target first frequency at 15 C (Hz)
EI0 = MASS * (2 * F1 * L**2 / np.pi) ** 2
KE = -0.0036                   # relative change of E per degree C
ZETA, NMODE = 0.01, 3
FS, DUR = 80.0, 300.0         # sampling rate (Hz), record length (s)
SENSORS = np.array([1, 2, 3, 4, 5]) * L / 6


def modes(ei, mass):
    h = L / NEL
    n = 2 * (NEL + 1)
    k, m = np.zeros((n, n)), np.zeros((n, n))
    ke = np.array([[12, 6*h, -12, 6*h], [6*h, 4*h*h, -6*h, 2*h*h],
                   [-12, -6*h, 12, -6*h], [6*h, 2*h*h, -6*h, 4*h*h]]) / h**3
    me = mass * h / 420 * np.array([[156, 22*h, 54, -13*h], [22*h, 4*h*h, 13*h, -3*h*h],
                                    [54, 13*h, 156, -22*h], [-13*h, -3*h*h, -22*h, 4*h*h]])
    for e in range(NEL):
        s = slice(2 * e, 2 * e + 4)
        k[s, s] += ei[e] * ke
        m[s, s] += me
    keep = [i for i in range(n) if i not in (0, 2 * NEL)]
    k, m = k[np.ix_(keep, keep)], m[np.ix_(keep, keep)]
    ci = np.linalg.inv(np.linalg.cholesky(m))
    w, v = np.linalg.eigh(ci @ k @ ci.T)
    phi = np.zeros((n, NMODE))
    phi[keep] = (ci.T @ v)[:, :NMODE]
    phi = phi[0::2]
    x = np.linspace(0, L, NEL + 1)
    shape = np.array([np.interp(SENSORS, x, phi[:, i]) for i in range(NMODE)])
    return np.sqrt(w[:NMODE]) / 2 / np.pi, shape / np.abs(shape).max(axis=1, keepdims=True)


def record(f, shape, rng):
    """Acceleration at the sensors under white modal loading, shape (sensor, time)."""
    n = int(FS * DUR)
    fr = np.fft.rfftfreq(n, 1 / FS)
    out = np.zeros((len(SENSORS), n))
    for i in range(NMODE):
        frf = -fr**2 / (f[i]**2 - fr**2 + 2j * ZETA * f[i] * fr)
        q = np.fft.irfft(np.fft.rfft(rng.normal(size=n)) * frf, n) / f[i] ** 0.5
        out += shape[i][:, None] * q
    return out + rng.normal(0, 0.05, out.shape)

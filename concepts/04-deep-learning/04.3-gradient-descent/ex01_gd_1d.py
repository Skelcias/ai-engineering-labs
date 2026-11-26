import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path


def function(x):
    return (x - 3) ** 2


def derivative(x):
    return 2 * (x - 3)


etas = [0.1, 0.5, 1.0, 1.1]
fig, axs = plt.subplots(nrows=2, ncols=2, figsize=(10, 7))

for ax, eta in zip(axs.flat, etas):
    x = 10
    x_dots = [x]
    y_dots = [function(x)]

    for _ in range(20):
        x = x - eta * derivative(x)
        x_dots.append(x)
        y_dots.append(function(x))

    # Parabole sur un intervalle qui couvre toute la trajectoire
    lo, hi = min(min(x_dots), -5), max(max(x_dots), 11)
    x_f = np.linspace(lo, hi, 400)
    ax.plot(x_f, function(x_f), color="lightgray", label="f(x) = (x - 3)²")

    # Trajectoire de la descente
    ax.plot(x_dots, y_dots, "o-", markersize=4, label="trajectoire")
    ax.plot(x_dots[0], y_dots[0], "go", label="départ")
    ax.plot(x_dots[-1], y_dots[-1], "rx", markersize=10, label="arrivée")

    ax.set_title(f"η = {eta}  ·  facteur 1 − 2η = {1 - 2 * eta:.1f}")
    ax.legend(fontsize=8)

fig.suptitle("Descente de gradient sur f(x) = (x - 3)², départ x₀ = 10, 20 pas")
plt.tight_layout()
graph_dir = Path(__file__).parent / "graphs"
graph_dir.mkdir(exist_ok=True)
plt.savefig(graph_dir / "gd_1d.png", dpi=150)

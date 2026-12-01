"""Compare forecasts available on November 30, 2026 on the same year-over-year scale."""
import json
from pathlib import Path

import matplotlib.pyplot as plt


def graficar(carpeta):
    informe = json.loads((carpeta/"verificacion.json").read_text(encoding="utf-8"))
    central = informe["referencia_segun_encuesta_a_doce_meses"]
    uniforme = informe["menor_amplitud_inflacion_trimestral"]
    meses = [3, 6, 9, 11, 12]
    claves = ["marzo_banco", "junio_banco", "septiembre_banco", "noviembre_eof", "diciembre_banco"]
    fig, ax = plt.subplots(figsize=(8.2, 4.7), layout="constrained")
    for k, nombre, color in ((central, "Referencia COFFEE", "#17695d"), (uniforme, "Senda más uniforme", "#976116")):
        cc = informe["equilibrios"][k]["contraste_ipc"]
        ax.plot(meses, [cc[h]["modelo_pct"] for h in claves], marker="o", color=color, lw=2, label=nombre)
    banco = [cc[h]["fuente_pct"] for h in claves if h.endswith("_banco")]
    ax.plot([3,6,9,12], banco, color="#35465e", ls="--", marker="s", lw=1.5, label="Pronóstico del Banco de la República")
    ax.scatter(11, cc["noviembre_eof"]["fuente_pct"], marker="D", color="#865b88", zorder=5, label="Encuesta Fedesarrollo–bvc")
    ax.set_xticks([3,6,9,11,12], ["Mar.", "Jun.", "Sep.", "Nov.", "Dic."])
    ax.set(xlim=(2.7,12.4), ylim=(2.8,8.4), ylabel="Variación del IPC en doce meses (%)", xlabel="2027")
    ax.grid(axis="y", alpha=.22)
    ax.spines[["top","right"]].set_visible(False)
    ax.set_title("Inflación en Colombia", loc="left", fontsize=16, weight="semibold", pad=12)
    ax.legend(loc="upper left", ncol=2, frameon=False, fontsize=9)
    fig.savefig(carpeta/"inflacion_2027.png", dpi=155, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    graficar(Path(__file__).resolve().parents[1]/"outputs/coffee_original_2026t4/salario_por_hora")

"""Run the no-default primary-balance transition from explicitly supplied states and paths."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "replication"))
from coffee_primary_balance import PrimaryBalanceModel, ProgramaFiscal, TOLERANCIA_ESTACIONARIA


def ejecutar(insumos, calibracion=None, *, cierre=None):
    estado = insumos["estado_inicial"]
    if cierre is not None:
        heredados = cierre["estado_inicial"] if "estado_inicial" in cierre else cierre["estado_inicial_parcial"]
        if "periodo_inicial" in cierre:
            if cierre["periodo_inicial"] != "2027-T1":
                raise ValueError("Esta aplicación inicia en 2027-T1")
            extras = (heredados.keys() | estado.keys()) - set(PrimaryBalanceModel.estados_heredados)
            if extras:
                raise ValueError(f"Estas variables no son datos de apertura: {sorted(extras)}")
        conflictos = sorted(k for k in heredados.keys() & estado.keys() if heredados[k] != estado[k])
        if conflictos:
            raise ValueError(f"Valores de estado distintos de los del cierre seleccionado: {conflictos}")
        estado = heredados | estado
    modelo = PrimaryBalanceModel(**insumos["coeficientes"], solution=calibracion)
    series, verificacion = modelo.comparar_horizontes(
        estado, ProgramaFiscal(**insumos["programa"]),
        insumos["horizonte_corto"], insumos["trimestres_a_informar"], insumos["tolerancia_horizonte"],
        insumos.get("tolerancia_residuo_estacionario_terminal", TOLERANCIA_ESTACIONARIA))
    filas = [
        {"periodo": f"{2027+t//4}-T{1+t%4}", **{k: float(v[t]) for k, v in series.items()}}
        for t in range(insumos["trimestres_a_informar"])
    ]
    return dict(trimestres=filas, verificacion=verificacion)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("insumos", type=Path, help="JSON con los estados y el programa trimestral")
    parser.add_argument("--cierre", type=Path, help="JSON con estado_inicial o estado_inicial_parcial. Suministre los estados restantes en los insumos.")
    parser.add_argument("--calibracion", type=Path, help="Solución estacionaria; por defecto se usa steady_state_g26_r31")
    parser.add_argument("--salida", type=Path, help="Destino del JSON; por defecto se imprime en pantalla")
    args = parser.parse_args()
    insumos = json.loads(args.insumos.read_text(encoding="utf-8"))
    calibracion = json.loads(args.calibracion.read_text(encoding="utf-8")) if args.calibracion else None
    cierre = json.loads(args.cierre.read_text(encoding="utf-8")) if args.cierre else None
    resultado = ejecutar(insumos, calibracion, cierre=cierre)
    texto = json.dumps(resultado, ensure_ascii=False, allow_nan=False, indent=2)
    if args.salida:
        args.salida.write_text(texto+"\n", encoding="utf-8")
    else:
        print(texto)
    control = resultado["verificacion"]
    if not control["ventana_verificada"]:
        parser.exit(2, "Trayectoria candidata. Revise las diferencias entre horizontes, la continuación estacionaria y la curvatura de la inversión.\n")


if __name__ == "__main__":
    main()

"""Create the editable Overleaf manuscript from the article published on the website."""
import argparse
import hashlib
import re
from pathlib import Path
from urllib.parse import quote

from lxml import html


ROOT = Path(__file__).resolve().parents[1]
SIMBOLOS = dict(zip("ΓΛΠΦαβδζθπρστφℓ−×ᵢ", (
    r"\Gamma", r"\Lambda", r"\Pi", r"\Phi", r"\alpha", r"\beta", r"\delta", r"\zeta", r"\theta",
    r"\pi", r"\rho", r"\sigma", r"\tau", r"\phi", r"\ell", "-", r"\times", "_{i}",
)))
ESCAPES = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
           "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
SIGNO = re.compile(r"[A-Za-zΓΛΠΦαβδζθπρστφℓ][\u0303\u0304]|[ΓΛΠΦαβδζθπρστφℓ−×ᵢ]")


def matematica(cadena):
    salida = []
    for token in re.findall(r"[A-Za-z]+|[^\s]|\s+", cadena or ""):
        if token.isspace():
            salida.append(" ")
        elif token in ("\u0303", "\u0304"):
            anterior = salida.pop().rstrip()
            salida.append((r"\tilde" if token == "\u0303" else r"\bar") + "{" + anterior + "}")
        elif token == "exp":
            salida.append(r"\exp ")
        elif token.isascii() and token.isalpha() and len(token) > 1:
            salida.append(r"\mathrm{" + token + "}")
        elif token in SIMBOLOS:
            salida.append(SIMBOLOS[token] + " ")
        elif token in "{}%&#":
            salida.append("\\" + token)
        else:
            salida.append(token)
    return "".join(salida)


def formula(nodo):
    partes = [matematica(nodo.text)]
    for hijo in nodo:
        if hijo.tag == "br":
            partes.append(r" \\" + "\n")
        elif hijo.tag == "i":
            partes.append(formula(hijo))
        elif hijo.tag in ("sub", "sup"):
            partes.append(("_" if hijo.tag == "sub" else "^") + "{" + formula(hijo) + "}")
        else:
            raise ValueError(f"Revisar marcado matemático {hijo.tag}")
        partes.append(matematica(hijo.tail))
    return "".join(partes)


def partes_texto(cadena):
    cadena = cadena or ""
    inicio = 0
    for signo in SIGNO.finditer(cadena):
        if signo.start() > inicio:
            yield False, "".join(ESCAPES.get(c, c) for c in cadena[inicio:signo.start()])
        yield True, matematica(signo.group())
        inicio = signo.end()
    if inicio < len(cadena):
        yield False, "".join(ESCAPES.get(c, c) for c in cadena[inicio:])


def enlace(nodo):
    url = quote(nodo.attrib["href"], safe=":/?&=#%_-.()").replace("%", r"\%").replace("#", r"\#").replace("&", r"\&")
    return r"\href{" + url + "}{" + prosa(nodo) + "}"


def prosa(nodo):
    fragmentos = list(partes_texto(nodo.text))
    for hijo in nodo:
        if hijo.tag in ("i", "sub", "sup"):
            contenido = formula(hijo)
            if hijo.tag == "sub":
                contenido = "_{" + contenido + "}"
            if hijo.tag == "sup":
                contenido = "^{" + contenido + "}"
            fragmentos.append((True, contenido))
        elif hijo.tag == "strong":
            fragmentos.append((False, r"\textbf{" + prosa(hijo) + "}"))
        elif hijo.tag == "a":
            fragmentos.append((False, enlace(hijo)))
        else:
            raise ValueError(f"Revisar marcado en una frase: {hijo.tag}")
        fragmentos.extend(partes_texto(hijo.tail))
    texto, matematicas = [], []
    for es_matematica, valor in fragmentos + [(False, "")]:
        if es_matematica:
            matematicas.append(valor)
        else:
            if matematicas:
                texto.append(r"\(" + "".join(matematicas) + r"\)")
                matematicas.clear()
            texto.append(valor)
    return "".join(texto)


def cuadro(nodo):
    filas = nodo.xpath(".//tr")
    columnas = len(filas[0])
    if columnas == 3:
        formato = "@{}X X r@{}"
    else:
        formato = "@{}X" + (r" >{\raggedleft\arraybackslash}p{.17\linewidth}" * (columnas-1)) + "@{}"
    texto = [r"\par\medskip\noindent\begin{minipage}{\linewidth}\small",
             r"\textbf{" + prosa(nodo.find("caption")) + r"}\par\smallskip",
             r"\begin{tabularx}{\linewidth}{" + formato + r"}\toprule"]
    for i, fila in enumerate(filas):
        assert len(fila) == columnas
        celdas = [prosa(c) for c in fila]
        if i == 0:
            celdas = [r"\textbf{" + c + "}" for c in celdas]
        texto.append(" & ".join(celdas) + r" \\")
        if i == 0:
            texto.append(r"\midrule")
    texto.append(r"\bottomrule\end{tabularx}\end{minipage}\par\medskip")
    return "\n".join(texto)


def exportar(origen):
    raw = origen.read_bytes()
    articulo, = html.fromstring(raw.decode("utf-8")).xpath("//article")
    encabezado = articulo.find("header")
    titulo = prosa(encabezado.find("h1"))
    fecha = encabezado.xpath(".//time")[0].text_content()
    partes = [
        "% HTML SHA-256: " + hashlib.sha256(raw).hexdigest(),
        r"""\documentclass[11pt,letterpaper]{article}
\usepackage{iftex}
\ifPDFTeX\usepackage[utf8]{inputenc}\usepackage[T1]{fontenc}\fi
\usepackage[spanish,es-nodecimaldot]{babel}
\usepackage[margin=2.54cm]{geometry}
\usepackage{amsmath,amssymb,booktabs,tabularx}
\usepackage[hidelinks,unicode]{hyperref}
\setlength{\emergencystretch}{2em}
\setcounter{secnumdepth}{0}""",
        r"\title{" + titulo + "}", r"\author{Oliver Pardo}",
        r"\date{Documento de trabajo en preparación \\ " + fecha + "}",
        r"\begin{document}", r"\maketitle",
    ]
    for seccion in articulo.findall("section"):
        for nodo in seccion:
            if nodo.tag == "h2":
                partes.append(r"\section{" + prosa(nodo) + "}")
            elif nodo.tag == "table":
                partes.append(cuadro(nodo))
            elif nodo.tag == "p" and nodo.get("class") == "eq":
                partes.append("\\begin{gather*}\n" + formula(nodo).strip() + "\n\\end{gather*}")
            elif nodo.tag == "p" and nodo.get("class") == "sources":
                partes.append(r"{\small\noindent " + r" \(\cdot\) ".join(enlace(a) for a in nodo.findall("a")) + r"\par}")
            elif nodo.tag == "p":
                partes.append(prosa(nodo))
            else:
                raise ValueError(f"Bloque del artículo sin traducir: {nodo.tag}")
    return "\n\n".join(partes + [r"\end{document}"]) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proyecto", type=Path, help="Directorio de salida del manuscrito para Overleaf")
    parser.add_argument("--origen", type=Path, default=ROOT / "paper/index.html")
    parser.add_argument("--comprobar", action="store_true", help="Comprobar que HTML y LaTeX corresponden a la revisión actual")
    args = parser.parse_args()
    tex = exportar(args.origen)
    if args.comprobar:
        coincide_tex = (args.proyecto/"main.tex").read_text(encoding="utf-8") == tex
        coincide_html = (args.proyecto/"paper.html").read_bytes() == args.origen.read_bytes()
        if not (coincide_tex and coincide_html):
            parser.exit(1, "Las copias del manuscrito corresponden a revisiones distintas.\n")
    else:
        args.proyecto.mkdir(parents=True, exist_ok=True)
        (args.proyecto/"main.tex").write_text(tex, encoding="utf-8", newline="\n")
        (args.proyecto/"paper.html").write_bytes(args.origen.read_bytes())

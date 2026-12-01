# Publicación del manuscrito

Por decisión del autor del 1 de diciembre de 2026, cada revisión del paper se publica en tres destinos.

| Destino | Entrega |
|---|---|
| [Repositorio del modelo](https://github.com/oliverpardo1979/coffee) | `paper/index.html` y los cálculos que sustentan los resultados nuevos |
| [Proyecto de Overleaf](https://github.com/oliverpardo1979/reverse-coffee) | `main.tex` editable, `paper.pdf` compilado y `paper.html` idéntico al del modelo |
| [Sitio del autor](https://oliverpardoeconomia.com/investigacion/coffee) | Artículo completo en la sección Investigación |

Antes de actualizar, cotejar los cambios del autor en Overleaf con la última revisión publicada e incorporarlos al texto común. Editar el artículo, conservar la definición de equilibrio, las ecuaciones y las seis secciones acordadas. La fecha del manuscrito indica su revisión y el corte de datos se identifica en la calibración.

Desde la raíz de `coffee`, el exportador genera ambas versiones en una carpeta de preparación. Requiere Python y `lxml`. Compilar `main.tex` con Tectonic o LaTeX y guardar el PDF con el nombre `paper.pdf` en `reverse-coffee`. Revisar el PDF y los enlaces del sitio. Verificar en las ramas publicadas de ambos repositorios que las copias HTML son idénticas y que el archivo TeX identifica la huella del HTML vigente. [Exportador](../scripts/exportar_paper_overleaf.py)

```sh
python scripts/exportar_paper_overleaf.py carpeta_de_preparacion
python scripts/exportar_paper_overleaf.py carpeta_de_preparacion --comprobar
```

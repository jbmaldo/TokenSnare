# Informe TokenSnare - Allsafe

## Compilar el informe

Para generar el PDF del informe, ejecutar:

```bash
cd informe
pdflatex informe_allsafe.tex
pdflatex informe_allsafe.tex  # Segunda vez para el índice
```

Se ejecuta dos veces para que el índice se genere correctamente.

## Requisitos

- pdflatex (incluido en TeX Live o MiKTeX)

### Instalación en Ubuntu/Debian

```bash
sudo apt install texlive-latex-base texlive-lang-spanish texlive-latex-extra
```

### Instalación en macOS

```bash
brew install --cask mactex
```

## Archivos

- `informe_allsafe.tex` - Código fuente LaTeX (editar este)
- `informe_allsafe.pdf` - PDF generado (no editar directamente)

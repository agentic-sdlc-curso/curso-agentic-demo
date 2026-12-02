---
name: describir-pr
description: Redacta la descripción de una pull request a partir de los datos reales de la rama (commits y archivos cambiados). Úsala cuando te pidan preparar, escribir o redactar la descripción de una PR.
---

# Describir una PR

Esta skill obtiene los datos de la rama con un script. El script **no modifica ningún archivo**.

## Pasos
1. Desde la raíz del repositorio, ejecuta:
   `.\.github\skills\describir-pr\describir.ps1`
2. Si el script muestra archivos sin commit, avisa de que no entrarán en la PR.
3. Si no te han indicado el número del work item, pregúntalo y detente.
4. Redacta la descripción con el formato de abajo, usando **solo** los datos del script. No inventes cambios, pruebas ni resultados.
5. Entrega la descripción en un único bloque de Markdown, lista para copiar.

## Formato
```
## Qué cambia
Una o dos frases, a partir de los mensajes de los commits.

## Archivos
Un punto por archivo cambiado, con las líneas añadidas y quitadas.

## Cómo se ha comprobado
Pendiente: indícalo tú.

## Work item
AB#<número>
```
La sección «Cómo se ha comprobado» se deja siempre así: no la deduzcas.

## Límites
- No crees la PR, no hagas commits ni push.
- Si el script falla, muestra el error tal cual y detente.
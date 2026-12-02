---
name: revisar-historia
description: Pide al Reviewer la revisión de una historia con su especificación y los archivos del cambio. Se lanza a mano con /revisar-historia <historia> <archivos>.
disable-model-invocation: true
---
# Revisar una historia

El usuario escribe los datos detrás del comando, por ejemplo:
`/revisar-historia H2 app/main.py tests/test_x.py`

1. Si no indica la historia, pregunta cuál es y detente. No supongas ninguna.
2. Lee la especificación `docs/specs/<historia>.md`. Si no existe, dilo y detente.
3. Si no indica los archivos del cambio, pídele que pegue la salida de
   `git diff --name-only main...HEAD -- app tests` y detente.
4. Con la especificación y los archivos, revisa siguiendo tus instrucciones de Reviewer.
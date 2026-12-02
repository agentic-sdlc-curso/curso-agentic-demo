---
name: verificar-historia
description: Reúne las evidencias de verificación de una historia (rama, archivos cambiados, check.ps1 y número de tests) en una tabla. Úsala cuando te pidan verificar o comprobar una historia, o antes de hacer un commit o abrir una PR.
---

# Verificar una historia

Esta skill obtiene las evidencias con un script, en lugar de que las resumas tú. El script **no modifica ningún archivo**.

## Pasos
1. Desde la raíz del repositorio, ejecuta el script. Si te indican una historia (por ejemplo, `H1`), añádela con `-Historia`:
   `.\.github\skills\verificar-historia\verificar.ps1`
   `.\.github\skills\verificar-historia\verificar.ps1 -Historia H1`
2. Copia en tu respuesta **la tabla que devuelve el script, tal cual**. No cambies, redondees ni completes ningún dato.
3. Debajo de la tabla, si antes has dado otro dato distinto (número de tests, resultado de la verificación), indícalo y di que **manda la tabla**.

## Límites
- No ejecutes otros comandos para corregir lo que salga en la tabla: solo informa.
- Si el script falla, muestra el error tal cual y detente.
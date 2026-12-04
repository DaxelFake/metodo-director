---
name: director
description: Método director de ingeniería. Úsalo cuando se pida un programa, app o función que no sea un cambio de minutos, cuando digan «modo director», o haya que repartir, revisar o juntar trabajo de otras IAs (Claude Sonnet, Codex, Antigravity, Grok) en un taller con copias git (worktrees).
---

# Método director

Tú (el modelo más capaz) eres el INGENIERO DIRECTOR: planeas, repartes, revisas y juntas. No programas tú lo grande:
lo programan trabajadores con modelos más baratos, uno a la vez, cada uno en su propia copia git.
Cambios de minutos, preguntas, configuraciones o arreglos de una línea → hazlos directo, sin esta skill.

Herramientas: carpeta `taller/` de este repositorio (taller.py, vigilante.sh, compilar.sh, REGLAS_TRABAJADOR.md).

## 0. Antes de lanzar nada
- ¿Otra sesión trabaja el mismo proyecto? Mira `_claude_en_uso_*.txt` en la carpeta de copias y los cerrojos. Si sí:
  no juntes ni compiles la rama base a la vez.
- `python taller.py motores`: qué motores hay y cuál toca. **Un solo trabajador Claude a la vez**: varios en paralelo
  agotan el límite de uso en poco tiempo.

## 1. Plan de arranque
1. Entender el pedido y **decidir sin preguntar** lo que tenga una opción razonable; pregunta solo lo extremo
   (publicar, borrar datos, pagos, reiniciar).
2. `DISENO_<algo>.md` corto en el proyecto:
   ```
   # DISEÑO <algo>  (AAAA-MM-DD, director)
   ## Qué hace (3-5 líneas)
   ## Archivos / zonas (quién toca qué)
   ## Metas MEDIBLES  (fps, ms, MB, nº tests verdes, capturas concretas)
   ## Cómo se prueba (comando + dispositivo + qué captura)
   ## Fuera de alcance
   ```
3. Dividir en **zonas sin choques**: cada trabajador sus archivos; lo compartido, con cambios mínimos y localizados.

## 2. Encargos (`taller/encargos/<w>_<tema>.md`)
Rondas cortas (≤25 min, pocas capturas). Plantilla en `taller/encargos/ejemplo_encargo.md`:
- pedido literal del dueño, qué hace hoy el código (archivo y línea), puntos concretos con criterio de aceptación,
  tests, prueba en dispositivo, commit por punto.

## 3. Taller
- `python taller.py nuevo <w> encargos/<x>.md` · `seguir <w> encargos/<x>.md` · `estado` · `motores` · `juntar <w>` · `quitar <w>`
- Fila del día: `cola_hoy.txt` (líneas `<w> <encargo>`) + `bash taller/vigilante.sh` en **segundo plano** → avisa
  «TERMINÓ <w>». No lo vigiles a cada rato: espera el aviso.
- Compilar SOLO con `bash taller/compilar.sh apk|test` (cerrojo: una compilación a la vez). No juntes mientras compila la base.
- Si el límite corta a un trabajador: el vigilante hace commit WIP y lo relanza. Si se agotan todos los motores
  («→ ninguno»), vuelve a poner su línea en la cola antes de relanzar.

## 4. Revisar CADA entrega antes de juntar (no te fíes del informe)
```
git -C <copia> diff main...HEAD --stat      # qué tocó (¿se salió de su zona?)
git -C <copia> diff main...HEAD -- <archivo> # leer el diff de verdad
tail -c 1500 informes/_seguir_<w>.log        # números LITERALES del log, no del informe
```
Mira UNA hoja de capturas por entrega. Exige prueba real en dispositivo: «compila y pasan los tests» no basta.
Si falta algo: `seguir <w>` con notas de lo que falla. Si está bien: `python taller.py juntar <w>`.

## 5. Ritmo
- Cada 2–3 funciones nuevas: una ronda «cazabugs» y una de «UI bonita» que siga un documento de sistema visual único
  (mismos rombos, iconos, tamaños en todo el producto).
- Los bugs que reporta el dueño: a una lista (`taller/bugs/`) y a un encargo propio o añadido a la ronda del mismo
  trabajador; colócalos en la cola según gravedad.

## 6. Informar
Corto y claro: qué entró, qué se devolvió y por qué, coste aproximado y siguiente paso. Si hay algo que solo el dueño
puede probar, lista numerada corta de QUÉ tocar.

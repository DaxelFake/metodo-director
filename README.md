# Método director

**Un modelo de IA alto dirige; modelos más baratos programan; nada entra sin revisión y prueba real.**

Una forma de trabajar con agentes de programación (Claude Code, Codex, Antigravity, Grok…) en proyectos grandes sin
quemar el límite de uso en una hora ni llenar el código de cosas que «compilan pero no funcionan».

*English: a Claude Code skill + small toolkit where a top model acts as engineering director — it plans, writes short
work orders, runs cheaper worker agents one at a time in separate git worktrees, reviews every diff, and only merges
work that was really tested on a device.*

## La idea

| Papel | Quién | Qué hace |
|---|---|---|
| **Director** | El modelo más capaz (p. ej. Claude Opus) | Entiende el pedido, escribe el diseño y los encargos, revisa cada diff, decide qué entra |
| **Trabajadores** | Modelos más baratos (Claude Sonnet, Codex, Antigravity, Grok) | Programan, compilan, prueban en el dispositivo y entregan un informe |
| **Vigilante** | Un script | Lanza la cola de encargos de uno en uno y avisa al director cuando acaba cada ronda |

Por qué funciona:
- **Escribir código es lo que más gasta**; revisar y decidir es donde un error sale caro. Cada modelo hace lo suyo.
- **Cada trabajador en su copia git** (worktree y rama propia): nadie pisa a nadie y la rama base solo recibe lo revisado.
- **Rondas cortas** (≤25 min) con encargos concretos: pedido literal, dónde está el código, criterio de aceptación.
- **Prueba real obligatoria**: «compila y pasan los tests» no basta; sin prueba en el dispositivo, la ronda se devuelve.
- **Un trabajador a la vez**, encadenando motores: si uno se queda sin créditos, el siguiente retoma en la misma copia.

## Contenido

```
skill/director/SKILL.md          la skill para Claude Code (el manual del director)
taller/taller.py                 lanzar, seguir, revisar estado y juntar trabajadores
taller/vigilante.sh              corre cola_hoy.txt de uno en uno y avisa «TERMINÓ <w>»
taller/compilar.sh               una compilación a la vez en toda la PC (cerrojo)
taller/REGLAS_TRABAJADOR.md      plantilla de reglas que recibe cada trabajador
taller/taller.ejemplo.json       configuración (repo, rama base, motores, modelo)
taller/encargos/ejemplo_encargo.md
```

## Instalar

1. Copia la skill a Claude Code:
   ```bash
   mkdir -p ~/.claude/skills && cp -r skill/director ~/.claude/skills/
   ```
2. Copia `taller/` a tu proyecto (o a donde quieras), y crea `taller/taller.json` a partir de `taller.ejemplo.json`:
   ruta del repo, rama base, dónde poner las copias y qué motores usar.
3. Adapta `compilar.sh` (tus comandos de compilar y de tests) y `REGLAS_TRABAJADOR.md` (tu proyecto, tus dispositivos,
   tus prohibiciones).
4. Necesitas `git`, `python` 3 y `bash`, y al menos uno de los CLI de agentes: `claude`, `codex`, `agy` o `grok`.

## Uso

En Claude Code, pide algo grande o di «modo director». El director:

```bash
python taller/taller.py nuevo interfaz taller/encargos/interfaz_portapapeles.md   # primer encargo
echo "interfaz taller/encargos/interfaz_iconos.md" >> taller/cola_hoy.txt           # más encargos a la fila
bash taller/vigilante.sh            # en segundo plano: avisa «TERMINÓ interfaz»
python taller/taller.py estado      # qué hay sin juntar
python taller/taller.py juntar interfaz   # solo tras revisar el diff y la prueba
```

## Avisos

- Los trabajadores se lanzan con permisos amplios (`--dangerously-skip-permissions` y equivalentes) **dentro de su copia
  git**. Úsalo en tu máquina, con tu código, y lee lo que juntas.
- No incluye credenciales ni llamadas a servicios propios: solo llama a los CLI que tengas instalados.

## Licencia

MIT

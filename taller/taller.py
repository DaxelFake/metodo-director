"""Taller del método director: el director (un modelo alto) lanza trabajadores IA (modelos más baratos), cada uno en su
propia copia git (worktree), y junta su trabajo solo después de revisarlo.

  python taller.py nuevo  <nombre> <encargo.md> [motor]   copia git aparte (rama trabajo/<nombre>) + primera ronda
  python taller.py seguir <nombre> <encargo.md> [--misma] ronda nueva (sesión nueva; --misma = retomar la anterior)
  python taller.py estado                                 trabajadores, motor, commits sin juntar
  python taller.py motores                                qué motor toca ahora y por qué
  python taller.py juntar <nombre>                        une la rama del trabajador a la rama base (solo el director)
  python taller.py quitar <nombre>                        borra su copia y su rama

Configuración en taller.json (junto a este archivo); ver taller.ejemplo.json.
Si un motor se agota a mitad de ronda, el siguiente de la cadena sigue en la MISMA copia git con una sesión nueva
(lee git log/diff para retomar). Informes en informes/.
"""
import json, os, re, subprocess, sys, uuid, datetime, time, shutil, glob

AQUI = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(AQUI, 'taller.json'), encoding='utf-8'))
REPO = os.path.expanduser(CFG['repo'])                       # repositorio principal
BASE = CFG.get('rama_base', 'main')
TALLER = os.path.expanduser(CFG.get('copias', '~/Taller'))   # donde viven las copias de los trabajadores
COPIAR = CFG.get('copiar_a_cada_copia', [])                  # archivos locales que no van en git (p. ej. local.properties)
CADENA = CFG.get('motores', ['claude'])                      # orden de preferencia: claude, codex, antigravity, grok
MODELO_CLAUDE = CFG.get('modelo_claude', 'sonnet')
MAX_CLAUDE = CFG.get('max_claude_a_la_vez', 1)
ESTADO = os.path.join(TALLER, 'estado.json')
INFORMES = os.path.join(AQUI, 'informes')
AGOTADO_HORAS = 6
LIMITE = re.compile(r'usage.?limit|rate.?limit|quota|insufficient|credits? (exhausted|limit)|out of credits|'
                    r'hit your .{0,20}limit|429|too many requests|billing|402|payment required|balance exhausted', re.I)


def git(*a, cwd=REPO, ok=True):
    r = subprocess.run(['git', *a], cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if ok and r.returncode: sys.exit('git ' + ' '.join(a) + ' falló:\n' + r.stderr)
    return r.stdout.strip()


def leer_estado():
    try: return json.load(open(ESTADO, encoding='utf-8'))
    except Exception: return {}


def guardar_estado(e):
    os.makedirs(TALLER, exist_ok=True)
    json.dump(e, open(ESTADO, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


# ---------- motores ----------
def disponible(motor):
    """(sirve, por qué)"""
    agot = leer_estado().get('_agotados', {}).get(motor)
    if agot and time.time() - agot < AGOTADO_HORAS * 3600:
        return False, 'agotado hace %.1f h' % ((time.time() - agot) / 3600)
    exe = {'claude': 'claude', 'codex': 'codex', 'antigravity': 'agy', 'grok': 'grok'}.get(motor)
    if not exe or not shutil.which(exe): return False, 'no instalado'
    if motor == 'claude':
        vivos = [c for c in glob.glob(os.path.join(TALLER, '_claude_en_uso_*.txt')) if time.time() - os.path.getmtime(c) < 4 * 3600]
        if len(vivos) >= MAX_CLAUDE: return False, 'ya hay %d trabajador(es) Claude' % len(vivos)
    return True, 'disponible'


def elegir(desde=None):
    for m in (CADENA[CADENA.index(desde):] if desde in CADENA else CADENA):
        if disponible(m)[0]: return m
    return None


def marcar_agotado(motor):
    e = leer_estado(); e.setdefault('_agotados', {})[motor] = time.time(); guardar_estado(e)


def lanzar(motor, prompt, cwd, sesion, nueva):
    """Devuelve (texto, coste_usd, sesion, salida_cruda, codigo)."""
    run = lambda a: subprocess.run(a, capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=cwd)
    if motor == 'claude':
        c = os.path.join(TALLER, '_claude_en_uso_%s.txt' % os.path.basename(cwd))
        open(c, 'w', encoding='utf-8').write(cwd)
        try:
            a = ['claude', '-p', prompt, '--model', MODELO_CLAUDE, '--dangerously-skip-permissions', '--output-format', 'json']
            r = run(a + (['--session-id', sesion] if nueva else ['--resume', sesion]))
        finally:
            try: os.remove(c)
            except OSError: pass
        try:
            j = json.loads(r.stdout[r.stdout.find('{'):])
            return j.get('result') or '', j.get('total_cost_usd', 0) or 0, j.get('session_id') or sesion, r.stdout[-8000:] + r.stderr[-4000:], r.returncode
        except Exception:
            return '', 0, sesion, r.stdout[-8000:] + r.stderr[-4000:], r.returncode or 1
    if motor == 'codex':
        ult = os.path.join(TALLER, '_ultimo_%s.txt' % uuid.uuid4().hex[:8])
        comunes = ['--json', '--dangerously-bypass-approvals-and-sandbox', '--skip-git-repo-check', '-o', ult]
        a = ['codex', 'exec'] + (['resume', sesion] if not nueva and sesion else []) + comunes + ([] if not nueva and sesion else ['-C', cwd]) + [prompt]
        r = run(a); sid = sesion
        for l in r.stdout.splitlines():
            try: d = json.loads(l)
            except ValueError: continue
            sid = d.get('thread_id') or d.get('session_id') or sid
        texto = ''
        try: texto = open(ult, encoding='utf-8').read(); os.remove(ult)
        except Exception: pass
        return texto, 0, sid, r.stdout[-8000:] + r.stderr[-4000:], r.returncode
    if motor == 'antigravity':
        a = ['agy', '-p', prompt, '--dangerously-skip-permissions', '--output-format', 'text']
        if not nueva: a.insert(1, '-c')
        r = run(a)
        return r.stdout, 0, 'ultima', r.stdout[-8000:] + r.stderr[-4000:], r.returncode
    if motor == 'grok':
        a = ['grok', '-p', prompt, '--cwd', cwd, '--always-approve', '--output-format', 'json']
        r = run(a + (['--session-id', sesion] if nueva else ['-r', sesion]))
        try:
            j = json.loads(r.stdout[r.stdout.find('{'):])
            return j.get('result') or j.get('text') or '', j.get('total_cost_usd', 0) or 0, sesion, r.stdout + r.stderr, r.returncode
        except Exception:
            return '', 0, sesion, r.stdout + r.stderr, r.returncode or 1
    raise ValueError(motor)


def correr(nombre, prompt, nueva, reglas=''):
    w = leer_estado()[nombre]
    motor = w.get('motor', CADENA[0]); sesion = w.get('sesion')
    t0 = datetime.datetime.now(); historia = []; texto = ''; coste = 0; crudo = ''
    while True:
        ok, porque = disponible(motor)
        if not ok:
            i = CADENA.index(motor) + 1 if motor in CADENA else 0
            sig = elegir(CADENA[i] if i < len(CADENA) else None)
            historia.append(f'{motor}: {porque} → {sig or "ninguno"}')
            if not sig: break
            # motor nuevo = sesión nueva: va el encargo ACTUAL completo y se le pide retomar lo hecho
            motor, sesion, nueva = sig, str(uuid.uuid4()), True
            base = prompt if (reglas and prompt.startswith(reglas[:80])) else (reglas + '\n\n# TU ENCARGO\n\n' + prompt)
            prompt = (base + '\n\n# RETOMAS el trabajo de otro trabajador IA que se quedó sin créditos. Mira '
                      '`git log --oneline -10` y `git status`/`git diff` en esta carpeta, sigue desde ahí y termina el encargo.')
        texto, coste, sesion, crudo, cod = lanzar(motor, prompt, w['dir'], sesion, nueva)
        if (cod != 0 or not texto.strip()) and LIMITE.search(crudo[-6000:]):
            historia.append(f'{motor}: se agotó a mitad ({LIMITE.search(crudo[-6000:]).group(0)})')
            marcar_agotado(motor); continue
        break
    os.makedirs(INFORMES, exist_ok=True)
    marca = t0.strftime('%Y%m%d_%H%M')
    if not texto.strip(): texto = '(sin respuesta)\n\n' + crudo[-5000:]
    ruta = os.path.join(INFORMES, f'{marca}_{nombre}.md')
    min_ = (datetime.datetime.now() - t0).total_seconds() / 60
    cab = f'# {nombre} — {marca} — motor {motor} ({min_:.1f} min, {coste:.2f} USD)\n'
    if historia: cab += '\nCambios de motor: ' + ' · '.join(historia) + '\n'
    open(ruta, 'w', encoding='utf-8').write(cab + '\n' + texto + '\n')
    w['motor'] = motor; w['sesion'] = sesion
    w['rondas'] = w.get('rondas', 0) + 1; w['coste'] = round(w.get('coste', 0) + coste, 3); w['ultimo'] = ruta
    e = leer_estado(); e[nombre] = w; guardar_estado(e)   # releer: otros pudieron escribir mientras tanto
    print(f'informe: {ruta}\nmotor: {motor} · coste ronda: {coste:.2f} USD · total {w["coste"]:.2f} USD · {min_:.1f} min')
    if historia: print('cambios de motor: ' + ' · '.join(historia))
    print('\n' + texto[-5000:])


def main():
    try: sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception: pass
    if len(sys.argv) < 2: sys.exit(__doc__)
    cmd = sys.argv[1]; e = leer_estado()
    reglas = open(os.path.join(AQUI, 'REGLAS_TRABAJADOR.md'), encoding='utf-8').read()
    if cmd == 'nuevo':
        nombre, encargo = sys.argv[2], open(sys.argv[3], encoding='utf-8').read()
        motor = sys.argv[4] if len(sys.argv) > 4 else elegir()
        if not motor: sys.exit('ningún motor disponible: ' + '; '.join(f'{m}: {disponible(m)[1]}' for m in CADENA))
        if nombre in e: sys.exit('ya existe; usa seguir o quitar')
        d = os.path.join(TALLER, nombre)
        git('worktree', 'add', '-b', 'trabajo/' + nombre, d, BASE)
        for f in COPIAR:   # archivos locales que no van en git pero hacen falta para compilar
            src = os.path.join(REPO, f)
            if os.path.isdir(src): shutil.copytree(src, os.path.join(d, f), dirs_exist_ok=True)
            elif os.path.exists(src): shutil.copy2(src, d)
        e[nombre] = {'dir': d, 'sesion': str(uuid.uuid4()), 'motor': motor, 'rama': 'trabajo/' + nombre,
                     'creado': datetime.datetime.now().isoformat(timespec='minutes')}
        guardar_estado(e)
        correr(nombre, reglas + '\n\n# TU ENCARGO\n\n' + encargo, True, reglas)
    elif cmd == 'seguir':
        nombre = sys.argv[2]; notas = open(sys.argv[3], encoding='utf-8').read()
        # Por defecto, sesión NUEVA por encargo: retomar la misma arrastra todo el historial y encarece cada ronda.
        if '--misma' not in sys.argv:
            e[nombre]['sesion'] = str(uuid.uuid4()); guardar_estado(e)
            correr(nombre, reglas + '\n\n# TU ENCARGO (sesión nueva; mira `git log --oneline -5` y `git status` en esta carpeta)\n\n'
                   + notas, True, reglas)
        else:
            correr(nombre, '# NOTAS DEL DIRECTOR (sigue las reglas de antes; termina con el informe y commit)\n\n' + notas, False, reglas)
    elif cmd in ('estado', 'motores'):
        if cmd == 'estado':
            for n, w in e.items():
                if n.startswith('_'): continue
                print(f"{n}: {w.get('motor')} · rama {w['rama']} · rondas {w.get('rondas', 0)} · {w.get('coste', 0)} USD · {w.get('ultimo', '')}")
                print('   ' + git('log', '--oneline', BASE + '..' + w['rama'], ok=False).replace('\n', '\n   '))
        for m in CADENA: print(f'  {m}: ' + ('sirve' if disponible(m)[0] else 'NO') + f' ({disponible(m)[1]})')
        print('  toca ahora: ' + str(elegir()))
    elif cmd == 'juntar':
        print(git('merge', '--no-ff', e[sys.argv[2]]['rama'], '-m', f'Juntar trabajo de {sys.argv[2]}'))
    elif cmd == 'quitar':
        nombre = sys.argv[2]
        git('worktree', 'remove', '--force', e[nombre]['dir'], ok=False)
        git('branch', '-D', e[nombre]['rama'], ok=False)
        e = leer_estado(); e.pop(nombre, None); guardar_estado(e); print('quitado', nombre)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()

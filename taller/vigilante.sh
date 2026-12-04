#!/bin/bash
# vigilante.sh — corre cola_hoy.txt de UNO en UNO, para que el límite de uso alcance para todo el día.
#   Cada línea de cola_hoy.txt:  <trabajador> <ruta/al/encargo.md>
# - Si no hay trabajador vivo, lanza la primera línea de la cola.
# - Si el límite de uso corta al trabajador: commit WIP, espera 20 min y lo relanza (hasta 15 veces).
# - Cuando un trabajador TERMINA, quita su línea de la cola y sale con «TERMINÓ <nombre>» para que el director
#   revise y junte; el director vuelve a lanzar el vigilante después. Sale también si la cola está vacía.
# Pensado para lanzarse en segundo plano desde el director (p. ej. run_in_background en Claude Code).
cd "$(dirname "$0")"
TALLER="${TALLER:-$HOME/Taller}"      # mismo sitio que "copias" en taller.json
PY="${PY:-python}"
COLA=cola_hoy.txt
actual=""; reintentos=0
vivo() { ls "$TALLER"/_claude_en_uso_*.txt >/dev/null 2>&1; }
lanzar() {  # $1 nombre  $2 encargo
  echo "$(date +%H:%M) lanzo $1 ($2)"
  (PYTHONIOENCODING=utf-8 "$PY" taller.py seguir "$1" "$2" > "informes/_seguir_$1.log" 2>&1 &)
  sleep 20
}
for i in $(seq 1 600); do   # hasta ~10 h
  if vivo; then sleep 60; continue; fi
  if [ -n "$actual" ]; then
    log="informes/_seguir_$actual.log"
    if grep -q "se agotó a mitad\|→ ninguno" "$log" 2>/dev/null; then
      reintentos=$((reintentos+1))
      git -C "$TALLER/$actual" add -A; git -C "$TALLER/$actual" commit -qm "WIP $actual (cortado por límite, vigilante)" 2>/dev/null
      if [ $reintentos -gt 15 ]; then echo "$(date +%H:%M) $actual cortado 15 veces, me rindo"; exit 2; fi
      echo "$(date +%H:%M) $actual cortado por el límite; espero 20 min y lo relanzo ($reintentos/15)"
      sleep 1200
      printf '\nRETOMA (vigilante %s): te cortó el límite; tu trabajo a medias está en un commit WIP. Sigue desde ahí.\n' "$(date +%H:%M)" >> "$enc"
      lanzar "$actual" "$enc"; continue
    fi
    echo "$(date +%H:%M) TERMINÓ $actual"; tail -3 "$log"
    sed -i "1{/^$actual /d}" "$COLA"
    exit 0
  fi
  linea=$(head -1 "$COLA" 2>/dev/null)
  [ -z "$linea" ] && { echo "$(date +%H:%M) cola vacía"; exit 0; }
  actual=${linea%% *}; enc=${linea#* }; reintentos=0
  lanzar "$actual" "$enc"
done
echo "vigilante: fin del tiempo"; exit 3

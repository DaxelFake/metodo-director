#!/usr/bin/env bash
# compilar.sh — compila en la carpeta actual (la copia git del trabajador), UNA compilación a la vez en toda la PC.
# Uso (desde la raíz de tu copia):  bash <ruta>/taller/compilar.sh [apk|test]
# Cambia los comandos de abajo por los de tu proyecto. Con varias compilaciones pesadas a la vez (Gradle, por ejemplo)
# el equipo se queda sin memoria: el cerrojo hace que cada trabajador espere su turno.
set -u
QUE="${1:-apk}"
CER="$(dirname "$0")/cerrojo_compilar.txt"
QUIEN="$(basename "$PWD")"
case "$QUE" in
  apk)  CMD=(./gradlew assembleRelease) ;;           # <- tu comando de compilar
  test) CMD=(./gradlew testDebugUnitTest) ;;         # <- tu comando de tests
  *) echo "uso: compilar.sh [apk|test]"; exit 2 ;;
esac
t0=$(date +%s)
while [ -f "$CER" ]; do
  edad=$(( $(date +%s) - $(stat -c %Y "$CER") ))
  [ $edad -gt 2700 ] && { echo "cerrojo viejo ($edad s), lo tomo"; break; }
  [ $(( $(date +%s) - t0 )) -gt 5400 ] && { echo "ERROR: 90 min esperando el cerrojo: $(cat "$CER")"; exit 3; }
  echo "esperando cerrojo: $(cat "$CER")"; sleep 60
done
echo "$QUIEN | $(date +%H:%M) | compilar.sh $QUE" > "$CER"
trap 'rm -f "$CER"' EXIT
LOG="build_taller.log"
"${CMD[@]}" > "$LOG" 2>&1; r=$?
grep -E "^e: |error:|FAILED|BUILD (SUCCESSFUL|FAILED)|tests completed" "$LOG" | head -40
if [ $r -eq 0 ]; then echo "COMPILA OK ($QUE, $(( ($(date +%s) - t0) / 60 )) min)"
else echo "NO COMPILA (código $r) — log completo en $PWD/$LOG"; fi
exit $r

#!/usr/bin/env bash
# Calculadora do Pomar OS (estilo macOS) no lugar do KCalc, que fica instalado como reserva (fora da Colheita e da
# Dock). Idempotente.
#   /usr/local/bin/macbook-calculadora                     o app
#   /usr/local/share/pomar/calculadora/motor.py            o motor das contas
#   /usr/local/share/applications/macbook-calculadora.desktop
#   /usr/local/share/applications/org.kde.kcalc.desktop    cópia do KCalc com NoDisplay=true (esconde da Colheita)
# Na Dock do usuário, o item do KCalc vira o da Calculadora (mesma posição).
# Uso (root): instalar.sh <usuário>        instalar.sh --remover <usuário>
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
remover=0; [ "${1:-}" = --remover ] && { remover=1; shift; }
U=${1:-${DESKTOP_USER:-}}
[ "$(id -u)" = 0 ] || { echo "ERRO: execute como root" >&2; exit 1; }
[ -n "$U" ] && UHOME=$(getent passwd "$U" | cut -d: -f6) || { echo "ERRO: informe o usuário" >&2; exit 1; }
G=$(id -gn "$U")
APPS=/usr/local/share/applications
L=$UHOME/.config/plank/dock1/launchers

# troca um item da Dock (plank) por outro, na mesma posição
trocar_dock(){ local de=$1 para=$2 f
  [ -d "$L" ] || return 0
  for f in "$L"/*-"$de".dockitem; do
    [ -f "$f" ] || continue
    printf '[PlankDockItemPreferences]\nLauncher=file://%s/%s.desktop\n' "$APPS" "$para" > "${f%-"$de".dockitem}-$para.dockitem"
    chown "$U:$G" "${f%-"$de".dockitem}-$para.dockitem"; rm -f "$f"
  done; }

if [ $remover = 1 ]; then
  rm -rf /usr/local/bin/macbook-calculadora /usr/local/share/pomar/calculadora "$APPS/macbook-calculadora.desktop" \
         "$APPS/org.kde.kcalc.desktop"
  trocar_dock macbook-calculadora org.kde.kcalc
  sed -i "s|$APPS/org.kde.kcalc.desktop|/usr/share/applications/org.kde.kcalc.desktop|" "$L"/*-org.kde.kcalc.dockitem 2>/dev/null || true
  echo "calculadora: removida (o KCalc volta)"; exit 0
fi

install -Dm755 "$AQUI/calculadora.py" /usr/local/bin/macbook-calculadora
install -Dm644 "$AQUI/motor.py" /usr/local/share/pomar/calculadora/motor.py
install -Dm644 "$AQUI/macbook-calculadora.desktop" "$APPS/macbook-calculadora.desktop"
python3 -m py_compile /usr/local/bin/macbook-calculadora /usr/local/share/pomar/calculadora/motor.py
rm -rf /usr/local/bin/__pycache__
# O KCalc continua instalado, só some da Colheita (e do menu)
if [ -f /usr/share/applications/org.kde.kcalc.desktop ]; then
  grep -v '^NoDisplay=' /usr/share/applications/org.kde.kcalc.desktop | sed '0,/^\[Desktop Entry\]/s//[Desktop Entry]\nNoDisplay=true/' \
    > "$APPS/org.kde.kcalc.desktop"
fi
trocar_dock org.kde.kcalc macbook-calculadora
update-desktop-database "$APPS" 2>/dev/null || true
echo "calculadora: instalada para $U"

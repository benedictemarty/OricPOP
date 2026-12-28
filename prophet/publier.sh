#!/bin/bash
# Publie les deux paquets de build/prophet sur prophet.3617.fr (sisko, CT 216, /srv/prophet/local/en-developpement).
# N'efface ni ne modifie aucun autre paquet. Usage : prophet/publier.sh [--maj]   (--maj : remplacer une version déjà en ligne)
set -euo pipefail
cd "$(dirname "$0")/../build/prophet"
HOTE=sbg; CT=216; MAJ=${1:-}
for p in princeofpersia-neo princeofpersia-oric; do [ -f "$p/desc.yaml" ] && [ -f "shots/$p.png" ]; done
A=$(mktemp); trap 'rm -f "$A"' EXIT
tar -C . -cf "$A" princeofpersia-neo princeofpersia-oric shots
T=/root/princeofpersia-prophet.tar
scp -q "$A" "$HOTE:$T"
ssh "$HOTE" "pct push $CT $T $T && rm -f $T && pct exec $CT -- bash -s -- $T '$MAJ'" <<'FIN'
set -euo pipefail
T=$1; MAJ=${2:-}; D=/srv/prophet/local/en-developpement; W=$(mktemp -d)
trap 'rm -rf "$W" "$T"' EXIT
for p in princeofpersia-neo princeofpersia-oric; do
  if [ -e "$D/$p" ] && [ "$MAJ" != --maj ]; then echo "$p est déjà en ligne (--maj pour le remplacer)"; exit 1; fi
done
tar -C "$W" --no-same-owner -xf "$T"
chown -R root:prophet "$W"; find "$W" -type d -exec chmod 750 {} +; find "$W" -type f -exec chmod 640 {} +
for p in princeofpersia-neo princeofpersia-oric; do
  rm -rf "${D:?}/$p"; mv "$W/$p" "$D/$p"; mv "$W/shots/$p.png" "/srv/prophet/shots/$p.png"
done
echo "fichiers en place"
systemctl start prophet-refresh.service && echo "rafraîchissement demandé" || echo "rafraîchissement refusé (délai de 5 minutes) : il se fera seul, dans l'heure"
FIN
for p in princeofpersia-neo princeofpersia-oric; do
  curl -sS -m 20 -o /dev/null -w "$p : HTTP %{http_code}\n" "https://prophet.3617.fr/app/$p"
done
echo "(un code 404 veut dire : pas encore dans le catalogue, attendre le prochain rafraîchissement)"

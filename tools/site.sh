#!/bin/sh
# The pages site in dist/site: the game as index.html, the duel page as duel.html and a room for a television as watch.html, beside the models they load, and — when there is one —
# `self-taught.txt`, the self-taught model's measured mean score, which the page shows.
#
#     sh tools/site.sh [self-taught mean score text]
set -eu
cd "$(dirname "$0")/.."
out=dist/site
rm -rf "$out"
mkdir -p "$out"
wac run --allow-read --allow-write --allow-run tools/build.wac web/play.wac dist/site-play --title "Tetris, learned from nothing"
cp dist/site-play/index.html "$out/duel.html"
# The game carries its model's weights, so the one file works anywhere, and keeps your moves in the browser's own
# storage, so it is granted files. It judges with nes-value (models/README.md).
# The model's look ahead, for the judge and for a match's AI, runs in copies of the page started in workers of their
# own (`modelWorker`), so it is built `--spawn modelWorker`.
wac run --allow-read --allow-write tools/flatten.wac models/nes-value.weights dist/nes-value.packed
wac run --allow-read --allow-write tools/embed.wac dist/nes-value.packed web/judgeweights.wac judgeWeights
# A match's AI plays by two networks of its own (src/opponent.wac).
wac run --allow-read --allow-write tools/flatten.wac models/record-value.weights dist/record-value.packed
wac run --allow-read --allow-write tools/embed.wac dist/record-value.packed web/opponentweights.wac opponentWeights
wac run --allow-read --allow-write tools/flatten.wac models/record-pruner.weights dist/record-pruner.packed pruner
wac run --allow-read --allow-write tools/embed.wac dist/record-pruner.packed web/prunerweights.wac prunerWeights
wac run --allow-read --allow-write --allow-run tools/build.wac web/game.wac dist/site-game --title "TurboStack" --grant read,write --spawn modelWorker
# Keep the game self-contained, including the two Latin font subsets and their licences.
{
  cat web/app/head.html
  printf '<script>'
  cat web/app/install.js
  echo '</script>'
  echo '<style>'
  for font in BarlowCondensed SpaceGrotesk; do
    case "$font" in BarlowCondensed) family=RallyDisplay ;; SpaceGrotesk) family=RallyText ;; esac
    printf '@font-face{font-family:%s;src:url(data:font/woff;base64,' "$family"
    base64 < "web/fonts/$font.woff" | tr -d '\n'
    echo ') format("woff");font-weight:700;font-display:swap}'
    echo '/*'
    cat "web/fonts/$font-OFL.txt"
    echo '*/'
  done
  echo '</style>'
} > dist/site-game/head.html
cp web/app/manifest.webmanifest web/app/stack-*.png "$out/"
# Insert after the generated CSP. Authorise the exact inline helper, never arbitrary scripts.
openssl dgst -sha256 -binary web/app/install.js > dist/site-game/install.sha256
hash=$(base64 < dist/site-game/install.sha256)
sed -e "/Content-Security-Policy/s|script-src |manifest-src 'self'; script-src 'sha256-$hash' |" \
    -e "/Content-Security-Policy/s|img-src data:|img-src 'self' data:|" \
    -e 's/interactive-widget=resizes-content/interactive-widget=resizes-content, viewport-fit=cover/' \
    -e '/<title>/r dist/site-game/head.html' dist/site-game/index.html > "$out/index.html"
# A room's match for a television: it embeds Zen for its graph and is granted nothing.
wac run --allow-read --allow-write --allow-run tools/build.wac web/watch.wac dist/site-watch --title "turbostack · watching a room"
cp dist/site-watch/index.html "$out/watch.html"
wac run --allow-write web/about.wac "$out/about.html"
cp models/self-taught.weights models/self-taught-dual.weights models/turbostack.weights "$out/"
if [ $# -gt 0 ]; then printf '%s' "$1" > "$out/self-taught.txt"; fi
touch "$out/.nojekyll"
echo "site: $out"

#!/usr/bin/env bash
set -euo pipefail
cd "$SOURCE"
export REVISION
REVISION=$(git rev-parse HEAD)
report="$RUNNER_TEMP/trivy.json"
args=(--scanners vuln --list-all-pkgs --severity HIGH,CRITICAL --format json --output "$report" --timeout 12m)
case "$TARGET" in
  sorgenti)
    "$RUNNER_TEMP/trivy" fs "${args[@]}" ./ui
    ;;
  ui-ghcr)
    # Parse the selected wizard without executing its code or resolving a mutable tag.
    IMAGE=$(python3 - <<'PY'
import ast
from pathlib import Path
import re
import sys

tree = ast.parse(Path("install.py").read_text(encoding="utf-8"))
pins = [node.value for node in tree.body if isinstance(node, ast.Assign)
        and any(getattr(t, "id", None) == "UI_IMAGE" for t in node.targets)]
if len(pins) != 1 or not isinstance(pins[0], ast.Constant):
    sys.exit("Digest UI assente o ambiguo. Seleziona un wizard dalla 1.1.2.")
image = pins[0].value
if not isinstance(image, str) or not re.fullmatch(
        r"ghcr[.]io/[a-z0-9-]+/teswa-personal-ui@sha256:[0-9a-f]{64}", image):
    sys.exit("Riferimento GHCR della UI non valido.")
print(image)
PY
    )
    echo "UI distribuita linux/$ARCH $IMAGE"
    ;;
  ui)
    IMAGE=teswa-ui:scan
    docker buildx build --pull --load --build-context teswa_assets=./assets \
      -f ui/Dockerfile.personal -t "$IMAGE" ./ui
    ;;
  waha)
    # Read the wizard's mapping without running code from a selected release.
    IMAGE=$(python3 - "$ARCH" <<'PY'
import ast
import pathlib
import sys
tree = ast.parse(pathlib.Path("install.py").read_text())
mapping, suffix = None, ""
for node in ast.walk(tree):
    if not isinstance(node, ast.Assign) or len(node.targets) != 1:
        continue
    name = getattr(node.targets[0], "id", "")
    if name == "tags" and isinstance(node.value, ast.Dict):
        mapping = ast.literal_eval(node.value)
    if name == "tag" and isinstance(node.value, ast.BinOp):
        suffix = ast.literal_eval(node.value.right)
if not mapping:
    sys.exit("Verificare la selezione del tag WAHA in install.py")
print("devlikeapro/waha:" + mapping[sys.argv[1]] + suffix)
PY
    )
    [[ "$IMAGE" =~ ^devlikeapro/waha:(arm|latest)(-[0-9.]+)?$ ]]
    ;;
  cloudflared)
    IMAGE=$(awk '$1 == "image:" && $2 ~ /^cloudflare\/cloudflared:/ {print $2}' personal/compose.yaml)
    [[ "$IMAGE" =~ ^cloudflare/cloudflared:[a-zA-Z0-9._-]+$ ]]
    ;;
  *) exit 2 ;;
esac
if [[ "$TARGET" != sorgenti ]]; then
  if [[ "$TARGET" != ui ]]; then
    docker pull --platform "linux/$ARCH" "$IMAGE"
  fi
  [[ "$(docker image inspect -f '{{.Architecture}}' "$IMAGE")" == "$ARCH" ]]
  export IMAGE IMAGE_ID IMAGE_DIGEST
  IMAGE_ID=$(docker image inspect -f '{{.Id}}' "$IMAGE")
  IMAGE_DIGEST=$(docker image inspect -f '{{join .RepoDigests ","}}' "$IMAGE")
  if [[ "$TARGET" == ui-ghcr ]]; then
    [[ ",$IMAGE_DIGEST," == *",$IMAGE,"* ]] || { echo "Digest UI inatteso" >&2; exit 1; }
  fi
  "$RUNNER_TEMP/trivy" image --image-src docker "${args[@]}" "$IMAGE"
  if [[ "$TARGET" == ui-ghcr ]]; then
    [[ "$(jq -r '.Metadata.ImageID' "$report")" == "$IMAGE_ID" ]] || {
      echo "Identificativo Trivy diverso da quello di Docker" >&2
      exit 1
    }
  fi
fi
python3 "$GITHUB_WORKSPACE/.github/scripts/report.py" "$report"

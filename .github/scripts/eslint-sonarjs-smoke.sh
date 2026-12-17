#!/usr/bin/env bash
# Pin: eslint 9.39.1 + eslint-plugin-sonarjs 3.0.1. 3.0.5 throws FunctionType.
# typescript-eslint parses the starter kit's .ts/.tsx; without it every file is a parse error.
set -eu
repo=$(CDPATH= cd -- "$(dirname "$0")/../.." && pwd)
config="$repo/presets/mas-stack-laravel-inertia-react/templates/eslint.clean.config.mjs"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/resources/js"
cp "$config" "$work/eslint.clean.config.mjs"
cat >"$work/resources/js/bad.js" <<'EOF'
function tooComplex(value) {
  if (value) {
    if (value) {
      if (value) {
        if (value) {
          if (value) {
            if (value) {
              if (value) {
                if (value) {
                  return value;
                }
              }
            }
          }
        }
      }
    }
  }
  return 0;
}
EOF
cat >"$work/resources/js/good.js" <<'EOF'
function fine(value) {
  return value;
}
EOF
cat >"$work/resources/js/bad.tsx" <<'EOF'
type Props = { label: string; count: number };
export function Badge({ label, count }: Props) {
  if (count) { if (count) { if (count) { if (count) { if (count) { if (count) { if (count) { if (count) {
    return <span>{label}</span>;
  } } } } } } } }
  return <span>{label}</span>;
}
EOF
cat >"$work/resources/js/good.tsx" <<'EOF'
type Props = { label: string };
export function Badge({ label }: Props) {
  return <span>{label}</span>;
}
EOF
(
  cd "$work"
  npm init -y >/dev/null
  npm install --silent eslint@9.39.1 eslint-plugin-sonarjs@3.0.1 typescript-eslint@8.46.2 typescript@5.9.3
  set +e
  npx eslint --no-config-lookup -c eslint.clean.config.mjs resources/js/bad.js >bad.out 2>bad.err
  bad_rc=$?
  npx eslint --no-config-lookup -c eslint.clean.config.mjs resources/js/good.js resources/js/good.tsx >good.out 2>good.err
  good_rc=$?
  npx eslint --no-config-lookup -c eslint.clean.config.mjs resources/js/bad.tsx >tsx.out 2>tsx.err
  tsx_rc=$?
  set -e
  if [ "$bad_rc" -ne 1 ] || ! grep -q sonarjs bad.out bad.err; then
    echo "eslint sonarjs debio fallar el archivo malo (rc=$bad_rc)" >&2
    cat bad.out bad.err >&2
    exit 1
  fi
  if [ "$tsx_rc" -ne 1 ] || ! grep -q sonarjs tsx.out || grep -q "Parsing error" tsx.out; then
    echo "eslint debio medir el .tsx con el parser de TypeScript (rc=$tsx_rc)" >&2
    cat tsx.out tsx.err >&2
    exit 1
  fi
  if [ "$good_rc" -ne 0 ]; then
    echo "eslint sonarjs debio aceptar el archivo bueno (rc=$good_rc)" >&2
    cat good.out good.err >&2
    exit 1
  fi
)
echo "eslint sonarjs ok"

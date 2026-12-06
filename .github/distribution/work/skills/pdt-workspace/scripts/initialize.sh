#!/bin/sh
# Explicit, single-writer initialization only. Reopening never calls this script.
set -eu
stop() { printf '%s\n' "$1" >&2; exit 1; }
[ "$#" -eq 1 ] || stop '選択した既存の空フォルダを1件指定してください。'
case "$1" in /*) ;; *) stop '絶対パスが必要です。' ;; esac
[ -d "$1" ] && [ ! -L "${1%/}" ] || stop '通常のフォルダを指定してください。'
dest=$(CDPATH= cd -P -- "$1" && pwd -P)
[ "$dest" != / ] || stop 'ルートを初期化しません。'
[ -r "$dest" ] && [ -x "$dest" ] && [ -w "$dest" ] || stop '対象を読み書きできません。'
for item in "$dest"/* "$dest"/.[!.]* "$dest"/..?*; do
  if [ -e "$item" ] || [ -L "$item" ]; then stop '空ではないため何も変更しません。'; fi
done
assets=$(CDPATH= cd -P -- "$(dirname -- "$0")/../assets" && pwd -P)
command -v unzip >/dev/null || stop 'この環境では新規展開できません（unzipが必要です）。'
unset UNZIP UNZIPOPT
unzip -tqq "$assets/workspace.zip" || stop '配布資材が読めません。'
[ "$(head -n 1 "$assets/workspace-readme.md")" = '# {{PROJECT_NAME}}' ] || stop 'READMEのひな型が一致しません。'
# Claim before writing. Leave an interrupted, nonempty folder closed to retries.
mkdir "$dest/_control"
(set -C; PDT_LABEL=${dest##*/} awk 'NR==1 {printf "# %s\n",ENVIRON["PDT_LABEL"]; next} {print}' "$assets/workspace-readme.md" > "$dest/README.md")
unzip -nqq "$assets/workspace.zip" -d "$dest"
# Publish the actual entry point last; never expose a half-written rules.md.
[ -s "$dest/_control/.rules-pending" ] && [ -f "$dest/_control/tasks.md" ] && [ -f "$dest/_control/context.md" ] || stop '初期化途中です。別の空フォルダを選んでください。'
mv -n "$dest/_control/.rules-pending" "$dest/_control/rules.md"
[ ! -e "$dest/_control/.rules-pending" ] || stop '規則が競合したため再開しません。'
printf '%s\n' '初期配置ができました。選択フォルダの _control/rules.md を読んでください。'

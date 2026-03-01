#!/bin/sh
# install_hooks.sh — Install project git hooks into .git/hooks/
#
# Run once after cloning (or whenever hooks change):
#   bash scripts/install_hooks.sh
#
# All hooks are stored in scripts/hooks/ and version-controlled.

set -e

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HOOKS_SRC="$REPO_ROOT/scripts/hooks"
HOOKS_DEST="$REPO_ROOT/.git/hooks"

if [ ! -d "$HOOKS_SRC" ]; then
    echo "❌  No hooks directory found at $HOOKS_SRC"
    exit 1
fi

echo "📎 Installing git hooks..."

for hook_file in "$HOOKS_SRC"/*; do
    hook_name="$(basename "$hook_file")"
    dest="$HOOKS_DEST/$hook_name"

    cp "$hook_file" "$dest"
    chmod +x "$dest"
    echo "   ✓ $hook_name → .git/hooks/$hook_name"
done

echo "✅ All hooks installed. They will run automatically on the relevant git events."

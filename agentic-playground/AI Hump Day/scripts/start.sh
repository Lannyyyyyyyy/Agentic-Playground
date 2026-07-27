#!/bin/bash
# Start the AI Hump Day dashboard server
# Usage: ./scripts/start.sh
#
# Opens the dashboard in your default browser at http://localhost:8930/dashboard/

set -e
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

PORT=8930

echo "🐱 Minion is preparing the stage…"
echo "📺 Dashboard URL: http://localhost:${PORT}/dashboard/"
echo "⌨️  Keyboard: ← → to navigate segments, Space to pause"
echo ""
echo "Press Ctrl+C to stop the server."
echo ""

# Open browser after a short delay (mac only)
if command -v open >/dev/null 2>&1; then
  (sleep 1 && open "http://localhost:${PORT}/dashboard/") &
fi

python3 -m http.server "$PORT"

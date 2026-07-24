#!/usr/bin/env bash
# run.sh — SoftBot Docker helper
set -e

COMMAND=${1:-expose}

case "$COMMAND" in
  up)
    echo "🚀 Starting SoftBot..."
    docker compose up --build -d
    echo "✅ Running at http://localhost:8000"
    ;;

  down)
    echo "🛑 Stopping SoftBot..."
    docker compose down

    # Stop any running ngrok
    pkill -f "ngrok" 2>/dev/null && echo "🛑 ngrok stopped" || true
    ;;

  logs)
    docker compose logs -f softbot
    ;;

  restart)
    echo "🔄 Restarting SoftBot..."
    docker compose down
    docker compose up --build -d
    echo "✅ Restarted at http://localhost:8000"
    ;;

  shell)
    echo "🐚 Opening shell inside container..."
    docker compose exec softbot bash
    ;;

  expose)
    # Check if ngrok is installed
    if ! command -v ngrok >/dev/null 2>&1; then
      echo "❌ ngrok not found."
      echo "Download it from https://ngrok.com/download"
      exit 1
    fi

    # Configure ngrok if needed
    if ! ngrok config check >/dev/null 2>&1; then
      echo "🔧 Configuring ngrok..."
      ngrok config add-authtoken 3FOKQRPsVA81ajTwdJ8qEW8KN4y_c8sWyFQPGK5nzrq88NZk
      echo "✅ ngrok configured."
    fi

    # Start SoftBot if it's not already running
    if ! docker compose ps | grep -q "running"; then
      echo "⚠️ SoftBot is not running. Starting it..."
      docker compose up --build -d
      echo "✅ SoftBot started."
    fi

    echo "🌐 Starting ngrok tunnel..."

    # Kill any previous ngrok instance
    pkill -f "ngrok" 2>/dev/null || true

    # Start ngrok in the background
    ngrok http 8000 >/dev/null 2>&1 &
    NGROK_PID=$!

    # Wait for ngrok API to become available
    echo "⏳ Waiting for ngrok..."
    for i in {1..15}; do
      URL=$(curl -s http://127.0.0.1:4040/api/tunnels \
        | grep -o 'https://[^"]*' \
        | head -n 1)

      if [ -n "$URL" ]; then
        break
      fi

      sleep 1
    done

    if [ -z "$URL" ]; then
      echo "❌ Failed to retrieve ngrok URL."
      kill $NGROK_PID 2>/dev/null || true
      exit 1
    fi

    echo ""
    echo "=============================================="
    echo "🚀 SoftBot is now publicly accessible!"
    echo ""
    echo "🌍 Local URL : http://localhost:8000"
    echo "🔗 Public URL: $URL"
    echo "=============================================="
    echo ""
    echo "Press Ctrl+C to stop the tunnel."

    # Stop ngrok on Ctrl+C
    trap 'echo ""; echo "🛑 Stopping ngrok..."; kill $NGROK_PID 2>/dev/null; exit 0' INT

    wait $NGROK_PID
    ;;

  *)
    echo "Usage: ./run.sh [up|down|logs|restart|shell|expose]"
    echo ""
    echo "  up       Build and start the container (default)"
    echo "  down     Stop the container + ngrok"
    echo "  logs     Tail live logs"
    echo "  restart  Rebuild and restart"
    echo "  shell    Open a bash shell inside the container"
    echo "  expose   Configure ngrok and expose SoftBot publicly"
    exit 1
    ;;
esac
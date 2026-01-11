#!/bin/bash

# Find the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Check if docker is available
if ! command -v docker &> /dev/null; then
    echo "Error: docker is not installed."
    exit 1
fi

# Run the CLI container using docker compose
# Uses the volume mount defined in docker-compose.yml (./output:/output)
# --rm: Remove container after exit
# tokensnare-cli: Service name
# "$@": Pass all arguments to the CLI
docker compose -f "$PROJECT_ROOT/docker-compose.yml" run --rm tokensnare-cli "$@"

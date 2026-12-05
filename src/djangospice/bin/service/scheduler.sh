#!/usr/bin/env bash

set -o errexit
set -o pipefail
set -o nounset

source "$(dirname "$0")/../core/helper.sh"

cd "$APP_DIR"
activate_venv

export PYTHONPATH="$APP_DIR"
export DJANGO_SETTINGS_MODULE="config.production"

echo "Starting Djangospice Scheduler..."

exec djangospice scheduler:work

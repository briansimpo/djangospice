#!/usr/bin/env bash

set -Eeuo pipefail

source "$(dirname "$0")/../core/helper.sh"

APP_NAME="$(basename "$APP_DIR")"

SERVICES=(
    app
    queue
    schedule
    scheduler
    task
)

ACTION="${1:-status}"
SERVICE="${2:-all}"

run_service() {
    local service="$1"
    supervisorctl "$ACTION" "${APP_NAME}_${service}"
}

case "$ACTION" in

    start|stop|restart|status)

        if [[ "$SERVICE" == "all" ]]; then
            echo "${ACTION^}ing $APP_NAME services..."

            for service in "${SERVICES[@]}"; do
                run_service "$service"
            done
        else
            if [[ ! " ${SERVICES[*]} " =~ " ${SERVICE} " ]]; then
                echo "ERROR: Unknown service: $SERVICE" >&2
                exit 1
            fi

            echo "${ACTION^}ing $APP_NAME $SERVICE..."
            run_service "$SERVICE"
        fi
        ;;

    reload)
        echo "Reloading Supervisor configuration..."
        supervisorctl reread
        supervisorctl update
        ;;

    *)
        echo "Usage: $0 {start|stop|restart|status|reload} [service|all]"
        exit 1
        ;;

esac

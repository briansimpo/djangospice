#!/usr/bin/env bash

set -o errexit
set -o pipefail
set -o nounset


# ============================================================
# Djangospice Deployment
# ============================================================

# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/../core/helper.sh"

APP_DIR="$(detect_app_dir)"
APP_NAME="$(basename "$APP_DIR")"

LOG_DIR="/var/log/$APP_NAME"
VENV_DIR="$APP_DIR/venv"
REQUIREMENTS_FILE="$APP_DIR/requirements/production.txt"

BIN_DIR="$APP_DIR/bin"
STUB_DIR="$BIN_DIR/supervisor"

SUPERVISOR_CONF_DIR="/etc/supervisor/conf.d"

ENV_FILE="$APP_DIR/.env"
ENV_EXAMPLE_FILE="$APP_DIR/.env-example"

USER="www-data"
GROUP="www-data"

PYTHON_BIN="${PYTHON_BIN:-python3}"

# ------------------------------------------------------------
# Root check
# ------------------------------------------------------------

if [[ "$EUID" -ne 0 ]]; then
    echo "ERROR: This deployment script must run as root." >&2
    exit 1
fi

# ------------------------------------------------------------
# Error handling
# ------------------------------------------------------------

trap 'echo "ERROR: Deployment failed at line $LINENO." >&2' ERR

# ------------------------------------------------------------
# Validate application
# ------------------------------------------------------------

if [[ ! -d "$APP_DIR" ]]; then
    echo "ERROR: Application directory does not exist: $APP_DIR" >&2
    exit 1
fi

if [[ ! -f "$REQUIREMENTS_FILE" ]]; then
    echo "ERROR: Production requirements not found: $REQUIREMENTS_FILE" >&2
    exit 1
fi

cd "$APP_DIR"

echo "============================================"
echo " Deploying: $APP_NAME"
echo " Application: $APP_DIR"
echo "============================================"

# ============================================================
# 1. SYSTEM DEPENDENCIES
# ============================================================

install_system_dependencies() {
    echo "[1/9] Installing system dependencies..."

    export DEBIAN_FRONTEND=noninteractive

    apt-get update -qq

    apt-get install -y -qq \
        redis-server \
        supervisor \
        nginx \
        python3 \
        python3-venv \
        python3-dev \
        python3-setuptools \
        build-essential \
        libpq-dev \
        libpango-1.0-0 \
        libpango1.0-dev \
        libcairo2 \
        libcairo2-dev \
        libffi-dev \
        libgdk-pixbuf2.0-0 \
        libpangocairo-1.0-0 \
        python3-certbot-nginx

    systemctl enable redis-server
    systemctl enable supervisor
    systemctl enable nginx
}

# ============================================================
# 2. SERVICE USER AND GROUP
# ============================================================

create_group_and_user() {
    echo "[2/9] Configuring service account..."

    if ! getent group "$GROUP" >/dev/null; then
        groupadd --system "$GROUP"
    fi

    if ! id "$USER" >/dev/null 2>&1; then
        useradd \
            --system \
            --gid "$GROUP" \
            --home-dir "$APP_DIR" \
            --no-create-home \
            --shell /usr/sbin/nologin \
            "$USER"
    fi

    # Ensure the service account has access to its group.
    usermod -aG "$GROUP" "$USER"
}

# ============================================================
# 3. PYTHON ENVIRONMENT
# ============================================================

setup_python_environment() {
    echo "[3/9] Configuring Python environment..."

    if [[ ! -d "$VENV_DIR" ]]; then
        "$PYTHON_BIN" -m venv "$VENV_DIR"
    fi

    local python="$VENV_DIR/bin/python"
    local pip="$VENV_DIR/bin/pip"

    "$python" -m pip install --upgrade pip setuptools wheel

    "$pip" install -r "$REQUIREMENTS_FILE"

    # Verify the Djangospice CLI is installed.
    if [[ ! -x "$VENV_DIR/bin/djangospice" ]]; then
        echo "ERROR: Djangospice CLI was not installed." >&2
        echo "Check the production requirements." >&2
        return 1
    fi

    echo "Djangospice CLI verified."
}

# ============================================================
# 4. APPLICATION PERMISSIONS
# ============================================================

set_permissions() {
    echo "[4/9] Configuring application permissions..."

    # Application source remains deployment-owned.
    # Do not recursively chown the entire application.

    chmod 755 "$APP_DIR"

    # Make application directories traversable by the service.
    find "$APP_DIR" \
        -type d \
        -not -path "$VENV_DIR*" \
        -exec chmod g+x {} +

    # Make deployment scripts executable.
    if [[ -d "$BIN_DIR" ]]; then
        find "$BIN_DIR" \
            -type f \
            -name "*.sh" \
            -exec chmod 755 {} +
    fi

    # Ensure the service account can write to runtime directories.
    for directory in \
        "$APP_DIR/media" \
        "$APP_DIR/tmp" \
        "$APP_DIR/temp"
    do
        if [[ -d "$directory" ]]; then
            chown -R "$USER:$GROUP" "$directory"
            chmod -R u+rwX,g+rwX "$directory"
        fi
    done
}

# ============================================================
# 5. LOG DIRECTORIES
# ============================================================

create_log_dirs() {
    echo "[5/9] Configuring log directories..."

    mkdir -p "$LOG_DIR"

    chown "$USER:$GROUP" "$LOG_DIR"
    chmod 755 "$LOG_DIR"
}

# ============================================================
# 6. ENVIRONMENT CONFIGURATION
# ============================================================

setup_env_file() {
    echo "[6/9] Configuring environment file..."

    if [[ ! -f "$ENV_FILE" ]]; then
        if [[ ! -f "$ENV_EXAMPLE_FILE" ]]; then
            echo "ERROR: Neither .env nor .env-example exists." >&2
            return 1
        fi

        cp "$ENV_EXAMPLE_FILE" "$ENV_FILE"
    fi

    # Secrets must not be writable by the application process.
    chown "root:$GROUP" "$ENV_FILE"
    chmod 640 "$ENV_FILE"
}

# ============================================================
# 7. STUB ENGINE
# ============================================================

generate_conf_files() {
    echo "[7/9] Generating configuration files..."

    if [[ ! -d "$STUB_DIR" ]]; then
        echo "ERROR: STUB_DIR does not exist: $STUB_DIR" >&2
        return 1
    fi

    local stub
    local target
    local owner
    local mode
    local output
    local temp_file
    local sed_script

    while IFS= read -r -d '' stub; do
        echo "Processing: $stub"

        # ----------------------------------------------------
        # Parse metadata
        # ----------------------------------------------------

        target=$(awk '/^# target=/{sub(/^# target=/, ""); print; exit}' "$stub")
        owner=$(awk '/^# owner=/{sub(/^# owner=/, ""); print; exit}' "$stub")
        mode=$(awk '/^# mode=/{sub(/^# mode=/, ""); print; exit}' "$stub")

        # ----------------------------------------------------
        # Validate metadata
        # ----------------------------------------------------

        if [[ -z "$target" ]]; then
            echo "ERROR: Missing # target in $stub" >&2
            return 1
        fi

        if [[ "$target" != /* ]]; then
            echo "ERROR: Target must be an absolute path: $target" >&2
            return 1
        fi

        if [[ -n "$mode" && ! "$mode" =~ ^[0-7]{3,4}$ ]]; then
            echo "ERROR: Invalid file mode '$mode' in $stub" >&2
            return 1
        fi

        output="$target"

        # ----------------------------------------------------
        # Prepare destination
        # ----------------------------------------------------

        mkdir -p "$(dirname "$output")"

        temp_file="$(mktemp "$(dirname "$output")/.djangospice.XXXXXX")"

        # ----------------------------------------------------
        # Render template
        # ----------------------------------------------------

        sed_script=(
            -e '/^# target=/d'
            -e '/^# owner=/d'
            -e '/^# mode=/d'
            -e "s|{{project_name}}|${APP_NAME}|g"
            -e "s|{{app_name}}|${APP_NAME}|g"
            -e "s|{{app_dir}}|${APP_DIR}|g"
            -e "s|{{log_dir}}|${LOG_DIR}|g"
            -e "s|{{venv_dir}}|${VENV_DIR}|g"
            -e "s|{{user}}|${USER}|g"
            -e "s|{{group}}|${GROUP}|g"
        )

        if ! sed "${sed_script[@]}" "$stub" > "$temp_file"; then
            rm -f "$temp_file"
            echo "ERROR: Failed rendering $stub" >&2
            return 1
        fi

        # ----------------------------------------------------
        # Apply ownership
        # ----------------------------------------------------

        if [[ -n "$owner" ]]; then
            if ! chown "$owner" "$temp_file"; then
                rm -f "$temp_file"
                echo "ERROR: Failed setting owner '$owner' for $output" >&2
                return 1
            fi
        fi

        # ----------------------------------------------------
        # Apply permissions
        # ----------------------------------------------------

        if [[ -n "$mode" ]]; then
            chmod "$mode" "$temp_file"
        else
            chmod 644 "$temp_file"
        fi

        # ----------------------------------------------------
        # Atomic replacement
        # ----------------------------------------------------

        if ! mv -f "$temp_file" "$output"; then
            rm -f "$temp_file"
            echo "ERROR: Failed writing $output" >&2
            return 1
        fi

        echo "Generated: $output"

    done < <(find "$STUB_DIR" -type f -name "*.stub" -print0)

    echo "Configuration generation completed."
}


# ============================================================
# 8. SUPERVISOR
# ============================================================

supervisor_includes() {
    local config="/etc/supervisor/supervisord.conf"
    local include_path="/etc/supervisor/conf.d/*/*.conf"

    echo "Configuring Supervisor application includes..."

    if grep -Fq "$include_path" "$config"; then
        echo "Supervisor includes already configured."
        return 0
    fi

    if grep -q '^\[include\]' "$config"; then
        sed -i "/^\[include\]/a files = $include_path" "$config"
    else
        cat >> "$config" <<EOF

[include]
files = $include_path
EOF
    fi

    echo "Supervisor application includes configured."
}


setup_supervisor() {
    echo "[8/9] Configuring Supervisor..."

    supervisor_includes

    generate_conf_files

    systemctl restart supervisor

    supervisorctl reread
    supervisorctl update

    echo "Supervisor configuration updated."
}

# ============================================================
# 9. DJANGO DEPLOYMENT TASKS
# ============================================================

run_django_tasks() {
    echo "[9/9] Running application deployment tasks..."

    local cli="$VENV_DIR/bin/djangospice"

    if [[ ! -x "$cli" ]]; then
        echo "ERROR: Djangospice executable not found." >&2
        return 1
    fi

    cd "$APP_DIR"

    "$cli" collectstatic --noinput
    "$cli" migrate
}

# ============================================================
# MAIN
# ============================================================

main() {
    install_system_dependencies
    create_group_and_user
    setup_python_environment
    set_permissions
    create_log_dirs
    setup_env_file
    setup_supervisor
    run_django_tasks

    echo
    echo "============================================"
    echo " Deployment completed successfully!"
    echo " Application: $APP_NAME"
    echo " Directory: $APP_DIR"
    echo " Service user: $USER"
    echo " Virtualenv: $VENV_DIR"
    echo " Logs: $LOG_DIR"
    echo "============================================"
}

main "$@"

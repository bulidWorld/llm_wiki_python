#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
COMPOSE_FILE="${ROOT_DIR}/docker-compose.prod.yml"
ENV_FILE="${ROOT_DIR}/.env"

FRONTEND_PORT="${FRONTEND_PORT:-3000}"
BACKEND_PORT="${BACKEND_PORT:-8000}"
POSTGRES_DB="${POSTGRES_DB:-llm_wiki}"
POSTGRES_USER="${POSTGRES_USER:-llm_wiki}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-$(openssl rand -hex 16 2>/dev/null || date +%s%N)}"
PUBLIC_HOST="${PUBLIC_HOST:-localhost}"
NEXT_PUBLIC_API_BASE_URL="${NEXT_PUBLIC_API_BASE_URL:-http://${PUBLIC_HOST}:${BACKEND_PORT}/api}"

log() {
  printf '\033[1;32m[deploy]\033[0m %s\n' "$*"
}

warn() {
  printf '\033[1;33m[deploy]\033[0m %s\n' "$*"
}

fail() {
  printf '\033[1;31m[deploy]\033[0m %s\n' "$*" >&2
  exit 1
}

run_sudo() {
  if [ "$(id -u)" -eq 0 ]; then
    "$@"
  elif command -v sudo >/dev/null 2>&1; then
    sudo "$@"
  else
    fail "需要 root 或 sudo 权限来安装 Docker。"
  fi
}

install_docker() {
  if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
    log "Docker 和 Docker Compose 已安装。"
    return
  fi

  log "开始安装 Docker 和 Docker Compose。"
  if command -v apt-get >/dev/null 2>&1; then
    run_sudo apt-get update
    run_sudo apt-get install -y ca-certificates curl gnupg
    run_sudo install -m 0755 -d /etc/apt/keyrings
    . /etc/os-release
    case "${ID}" in
      debian) docker_repo="debian" ;;
      ubuntu) docker_repo="ubuntu" ;;
      *)
        if printf '%s' "${ID_LIKE:-}" | grep -q "debian"; then
          docker_repo="ubuntu"
          warn "检测到 Debian/Ubuntu 衍生发行版 ${ID}，将使用 Docker Ubuntu 仓库。"
        else
          fail "当前 apt 发行版 ${ID} 未自动支持，请手动安装 Docker 后重试。"
        fi
        ;;
    esac
    if [ ! -f /etc/apt/keyrings/docker.gpg ]; then
      curl -fsSL "https://download.docker.com/linux/${docker_repo}/gpg" | run_sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
      run_sudo chmod a+r /etc/apt/keyrings/docker.gpg
    fi
    codename="${VERSION_CODENAME:-$(. /etc/os-release && echo "$VERSION_CODENAME")}"
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/${docker_repo} ${codename} stable" \
      | run_sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
    run_sudo apt-get update
    run_sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  elif command -v dnf >/dev/null 2>&1; then
    run_sudo dnf install -y dnf-plugins-core
    run_sudo dnf config-manager --add-repo https://download.docker.com/linux/fedora/docker-ce.repo
    run_sudo dnf install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  elif command -v yum >/dev/null 2>&1; then
    run_sudo yum install -y yum-utils
    run_sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
    run_sudo yum install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  elif command -v apk >/dev/null 2>&1; then
    run_sudo apk add --no-cache docker docker-cli-compose
  else
    fail "未识别的 Linux 包管理器，请手动安装 Docker 后重试。"
  fi

  run_sudo systemctl enable --now docker 2>/dev/null || run_sudo service docker start 2>/dev/null || true
  docker compose version >/dev/null 2>&1 || fail "Docker Compose 安装失败。"
}

write_env() {
  if [ -f "${ENV_FILE}" ] && [ "${FORCE_ENV:-0}" != "1" ]; then
    log ".env 已存在，保留现有配置。需要覆盖请设置 FORCE_ENV=1。"
    return
  fi

  log "生成生产 .env。"
  cat >"${ENV_FILE}" <<EOF
APP_NAME=LLM Wiki
APP_VERSION=0.1.0
ENV=production
POSTGRES_DB=${POSTGRES_DB}
POSTGRES_USER=${POSTGRES_USER}
POSTGRES_PASSWORD=${POSTGRES_PASSWORD}
DATABASE_URL=postgresql+psycopg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
REDIS_URL=redis://redis:6379/0
STORAGE_ROOT=/app/storage
BACKEND_PORT=${BACKEND_PORT}
FRONTEND_PORT=${FRONTEND_PORT}
NEXT_PUBLIC_API_BASE_URL=${NEXT_PUBLIC_API_BASE_URL}
EMBEDDING_MODEL=local-hash-embedding
EMBEDDING_DIMENSIONS=256
EMBEDDING_API_BASE_URL=
EMBEDDING_API_KEY=
ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY:-}
ANTHROPIC_BASE_URL=${ANTHROPIC_BASE_URL:-}
CLAUDE_MODEL=${CLAUDE_MODEL:-claude-sonnet-5}
CLAUDE_MAX_TOKENS=${CLAUDE_MAX_TOKENS:-2048}
CLAUDE_TEMPERATURE=${CLAUDE_TEMPERATURE:-0.2}
CLAUDE_TIMEOUT_SECONDS=${CLAUDE_TIMEOUT_SECONDS:-60}
RESEARCH_SEARCH_API_URL=
RESEARCH_SEARCH_API_KEY=
RESEARCH_MAX_RESULTS=5
RESEARCH_FETCH_TIMEOUT_SECONDS=12
PDF_PARSER_API_URL=
PDF_PARSER_API_KEY=
PDF_PARSER_TIMEOUT_SECONDS=600
LOG_LEVEL=INFO
CORS_ORIGINS=*
EOF
  chmod 600 "${ENV_FILE}"
}

wait_for_url() {
  local url="$1"
  local name="$2"
  local attempts="${3:-60}"
  local delay="${4:-3}"
  for _ in $(seq 1 "${attempts}"); do
    if curl -fsS --max-time 5 "${url}" >/dev/null 2>&1; then
      log "${name} 已就绪：${url}"
      return
    fi
    sleep "${delay}"
  done
  fail "${name} 启动超时：${url}"
}

main() {
  cd "${ROOT_DIR}"
  mkdir -p storage/raw storage/parsed storage/wiki storage/assets storage/vector

  install_docker
  write_env

  log "构建并启动服务。"
  docker compose --env-file "${ENV_FILE}" -f "${COMPOSE_FILE}" up -d --build

  wait_for_url "http://127.0.0.1:${BACKEND_PORT}/api/health" "Backend"
  wait_for_url "http://127.0.0.1:${FRONTEND_PORT}" "Frontend"

  log "部署完成。"
  log "Frontend: http://${PUBLIC_HOST}:${FRONTEND_PORT}"
  log "Backend:  http://${PUBLIC_HOST}:${BACKEND_PORT}/api"
  log "API Docs: http://${PUBLIC_HOST}:${BACKEND_PORT}/docs"
}

main "$@"

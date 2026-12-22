# Shared helpers for the database scripts. Sourced, never executed directly.

# read_env KEY: last KEY=value from the given .env file (quotes stripped).
read_env() {
  local key="$1"
  [[ -f "${ENV_FILE:-}" ]] || return 0
  sed -n "s/^${key}=//p" "$ENV_FILE" | tail -n 1 | sed -e 's/^["'\'']//' -e 's/["'\'']$//'
}

# normalize_database_url URL: SQLAlchemy/asyncpg URL -> libpq URL.
# asyncpg uses ?ssl=, libpq uses ?sslmode=.
normalize_database_url() {
  local url="$1"
  url="${url/postgresql+asyncpg:/postgresql:}"
  if [[ "$url" == *"ssl="* && "$url" != *"sslmode="* ]]; then
    local value="${url##*[?&]ssl=}"
    value="${value%%&*}"
    local mode="$value"
    case "$value" in
      true|1|require) mode="require" ;;
      false|0|disable) mode="disable" ;;
      verify-ca|verify-full|prefer|allow) mode="$value" ;;
      *) mode="require" ;;
    esac
    url="${url//ssl=${value}/sslmode=${mode}}"
  fi
  printf '%s' "$url"
}

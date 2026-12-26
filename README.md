# mailu-cli

CLI for the Mailu REST API, built to run with `uvx`.

## Usage with uvx

Run from PyPI (once published) or directly from GitHub / a local checkout:

```bash
uvx mailu-cli --help
uvx --from git+https://github.com/non7top/mailu-cli mailu-cli --help
uvx --from . mailu-cli --help
```

Verify GitHub release artifacts with build provenance attestation:

```bash
gh attestation verify mailu_cli-*.whl --repo non7top/mailu-cli
```

Or with environment variables:

```bash
export MAILU_URL="https://mail.example.com"
export MAILU_TOKEN="your-api-token"
uvx --from . mailu-cli domain list
```

If Mailu is mounted under a custom `WEB_API` path (instead of `/api`), pass that full path in `--url` or `MAILU_URL`:

```bash
export MAILU_URL="https://mail.example.com/custom-api"
```

## Configuration

Settings are resolved in order:

1. CLI flags (`--url`, `--token`, `--user-auth`, `--insecure`, `--cacert`, `--timeout`, `--profile`)
2. Environment variables (`MAILU_URL`, `MAILU_TOKEN`, `MAILU_USER_AUTH`, `MAILU_INSECURE`, `MAILU_CACERT`, `MAILU_TIMEOUT`, `MAILU_PROFILE`)
3. Profile in `$XDG_CONFIG_HOME/mailu-cli/config.toml` (default `~/.config/mailu-cli/config.toml`)

Save a profile (written with `0600` permissions):

```bash
mailu-cli config set --url https://mail.example.com --token your-api-token --default
```

Example `config.toml`:

```toml
default_profile = "prod"

[profiles.prod]
url = "https://mail.example.com"
token = "your-admin-api-token"
timeout = 30.0

[profiles.staging]
url = "https://mail-staging.example.com/custom-api"
token = "staging-token"
user_auth = "alice@mail-staging.example.com:user-app-token"
insecure = true
```

`--url` accepts the server root (`https://mail.example.com`), the API root (`https://mail.example.com/api` or custom `WEB_API`), or the v1 URL (`https://mail.example.com/api/v1`).

## Commands

- `domain`: `list`, `get`, `create`, `update`, `delete`, `dns`, `users`, `dkim {list,create,update,delete}`, `manager {list,add,get,remove}`
- `alternative`: `list`, `get`, `create`, `delete`, `dkim {list,create,update,delete}`
- `user`: `list`, `get`, `create`, `update`, `delete`, `setup-link`
- `alias`: `list`, `get`, `create`, `update`, `delete`, `by-domain`, `available-domains`, `me {list,update,delete}`, `random`
- `relay`: `list`, `get`, `create`, `update`, `delete`
- `token`: `list`, `get`, `create`, `update`, `delete`, `user {list,create}`
- `passkey`: `list`, `registration-options`, `register`, `delete`
- `swagger`: fetch `/v1/swagger.json`
- `config`: `path`, `show`, `set`, `unset`

Common workflows:

```bash
# Create user reading raw password from stdin (avoids shell history / ps exposure)
printf '%s\n' "$USER_PW" | mailu-cli user create alice@example.com --password-stdin

# Generate a single-use account setup or recovery link
mailu-cli user setup-link alice@example.com

# Create a random alias via the user-authenticated SimpleLogin endpoint (Authentication: email:token)
mailu-cli --user-auth "alice@example.com:user-token" alias random --hostname github.com --note "GitHub"
```

Pass `--json` (`-j`) before or after any command for raw JSON output.

## Shell Completions

Typer provides shell completion flags:

```bash
mailu-cli --show-completion
mailu-cli --install-completion
# Or explicitly for bash/zsh/fish:
_MAILU_CLI_COMPLETE=source_bash mailu-cli
```

## Development

All linting, testing, and `uvx` verification runs in a non-root container via `make`:

```bash
make build
make lint
make test
make uvx-check
make clean
```

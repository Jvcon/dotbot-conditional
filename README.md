# dotbot-conditional

Unified conditional plugin for [dotbot](https://github.com/anishathalye/dotbot).

## Directives

| Directive | Purpose |
|-----------|---------|
| `if` | Run nested `met`/`unmet` blocks based on conditions |
| `clink` | Per-destination conditional `link` (skip entries whose conditions fail) |

## Conditions (AND logic, all must match)

| Key | Values | Notes |
|-----|--------|-------|
| `platform` | `darwin` / `linux` / `win32` | matches `sys.platform`, `!` prefix negates |
| `distro` | `arch` / `ubuntu` / `anylinux` / `anybsd` | matches `distro.id()` (requires `distro` pkg) |
| `hostname` | string or list | short hostname; list = OR |
| `env` | `VAR` / `VAR=value` | env var presence or value match |

All string values support `!` prefix for negation. If the `distro` package is not
installed, `distro` conditions fail closed (no match) instead of silently matching.

## Dry run

`if` and `clink` declare `supports_dry_run`, so dotbot's `--dry-run` still
evaluates conditions and previews nested links without creating them.

## Installation

```bash
git submodule add https://github.com/Jvcon/dotbot-conditional.git
```

Then in your `install` script:

```bash
"${BASEDIR}/${DOTBOT_DIR}/${DOTBOT_BIN}" \
    -d "${BASEDIR}" -c "${CONFIG}" \
    --plugin-dir "${BASEDIR}/dotbot-plugins/dotbot-conditional"
```

## Examples

### `if` block

```yaml
- if:
    platform: darwin
    hostname: [work-mac, home-mac]
    met:
      - brewfile:
          file: bootstrap/Brewfile
    unmet:
      - shell:
          - command: echo "not macOS, skipping Brewfile"
```

### `clink` (conditional link)

```yaml
- clink:
    ~/.config/nvim/:
      path: configs/nvim/**
      glob: true
      platform: "!win32"
    ~/scoop/persist/neovim/:
      path: configs/nvim/**
      glob: true
      platform: win32
```

## Testing

```bash
pip install -r ../requirements.txt
python -m pytest tests/
```

## License

MIT
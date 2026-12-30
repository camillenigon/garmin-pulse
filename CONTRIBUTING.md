# Contributing

Use synthetic data for development.

Before submitting changes:

```bash
uv sync --locked
make check
make test-db
```

## Rules

- Never commit personal measurement data.
- Never commit API credentials.
- Add migrations instead of modifying applied migrations.
- Document measurement units and missing-value behavior.
- Include tests for new functionality.
- Update documentation when CLI behavior changes.

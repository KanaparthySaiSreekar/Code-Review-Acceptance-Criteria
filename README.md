# Diff Reviewer

Paste a git diff and get review findings, grouped by category and severity, in a web page or through an API.

## What it checks

| Category | Examples |
|---|---|
| Security | Hardcoded secrets, unsafe calls |
| Tests | Code changed without a matching test change |
| Clarity | Hard-to-read code, leftover `TODO` and `FIXME` comments |
| Best practices | Common language pitfalls |
| Performance | Patterns that tend to be slow |

The checks are pattern-based rules in `app.py`. No language model is involved, so results are instant and repeatable, but it will not catch logic errors.

Reviews are saved, and each finding can be moved between states such as open, acknowledged and resolved.

## Stack

Flask, SQLAlchemy, SQLite, plain JavaScript front end.

## Run it

```bash
pip install -r requirements.txt
python app.py            # http://localhost:5000
```

Review a branch from the command line:

```bash
git diff main...my-branch | jq -Rs '{diff: .}' | \
  curl -X POST http://localhost:5000/api/reviews -H "Content-Type: application/json" -d @-
```

[API.md](API.md) documents every endpoint.

## Tests

```bash
pytest test_app.py -v
```

The tests use an in-memory database, so they leave your saved reviews alone.

## License

MIT

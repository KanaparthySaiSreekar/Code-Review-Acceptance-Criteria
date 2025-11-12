# AI-Powered Code Review System

An intelligent, automated code review system that analyzes PR diffs and provides actionable feedback across multiple quality dimensions. Submit your code changes and receive instant, AI-powered insights about security vulnerabilities, missing tests, code clarity, and best practices.

## Features

- **Multi-Category Analysis**: Evaluates code across 5 key categories
  - 🔒 Security (SQL injection, hardcoded secrets, unsafe operations)
  - 🧪 Tests (coverage suggestions, test quality)
  - 📝 Clarity (readability, naming, documentation)
  - ⚡ Performance (algorithmic complexity, optimization opportunities)
  - ✨ Best Practices (error handling, logging, patterns)

- **Smart Finding System**
  - Each finding includes file location, line numbers, detailed message, and suggested fix
  - Severity levels: Critical, Major, Minor
  - State management: Open → Acknowledged → Resolved

- **Interactive Web Interface**
  - Live diff analysis (completes in ≤6 seconds)
  - Filter findings by category, severity, and state
  - Visual indicators and color-coded findings
  - Sample diff loader for quick testing

- **Persistent Data Storage**
  - Reviews and findings stored in SQLite database
  - Reload previous reviews anytime
  - Track finding resolution over time

- **RESTful API**
  - Complete REST API for integration
  - Auto-generated documentation
  - JSON output support for CI/CD pipelines

## Quick Start

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/KanaparthySaiSreekar/Code-Review-Acceptance-Criteria.git
cd Code-Review-Acceptance-Criteria
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Run the application**
```bash
python app.py
```

4. **Open your browser**
```
http://localhost:5000
```

### Running Tests

```bash
pytest test_app.py -v
```

The smoke test demonstrates the complete flow: submit diff → receive findings → persist & reload.

## Usage

### Web Interface

1. **Paste Your Diff**: Copy your `git diff` output into the text area
2. **Click "Run Review"**: Analysis completes in seconds
3. **Review Findings**: Browse categorized findings with suggestions
4. **Filter Results**: Use dropdowns to filter by category, severity, or state
5. **Manage Findings**: Mark as acknowledged or resolved

### Sample Workflow

```bash
# Generate a diff from your changes
git diff main...feature-branch > my-changes.diff

# Upload to the web interface or use the API
curl -X POST http://localhost:5000/api/reviews \
  -H "Content-Type: application/json" \
  -d "{\"diff\": \"$(cat my-changes.diff)\"}"
```

### Load Sample Diff

Click **"Load Sample Diff"** in the UI to see the system in action with intentional code issues for demonstration.

## API Documentation

Full API documentation available in [API.md](API.md).

### Quick API Examples

**Create a review:**
```bash
curl -X POST http://localhost:5000/api/reviews \
  -H "Content-Type: application/json" \
  -d '{"diff": "your-diff-content"}'
```

**Get review findings:**
```bash
curl http://localhost:5000/api/reviews/123/findings?category=Security
```

**Update finding state:**
```bash
curl -X PUT http://localhost:5000/api/findings/1/state \
  -H "Content-Type: application/json" \
  -d '{"state": "resolved"}'
```

## Architecture

### Backend (Flask + SQLAlchemy)

- **app.py**: Main Flask application and API routes
- **Database Models**:
  - `Review`: Stores review metadata and diff hashes
  - `Finding`: Individual code issues with category, severity, location
- **CodeReviewAnalyzer**: Core analysis engine with pattern matching and heuristics

### Frontend (Vanilla JS + CSS)

- **templates/index.html**: Single-page application
- **static/js/app.js**: Frontend logic and API integration
- **static/css/style.css**: Responsive, modern UI styling

### Analysis Categories

#### 1. Security 🔒
- SQL injection detection via string concatenation in queries
- Hardcoded secrets (passwords, API keys, tokens)
- Unsafe `eval()` or `exec()` usage
- Path traversal vulnerabilities
- Missing input validation

#### 2. Tests 🧪
- Missing test files for new code
- Test functions without assertions
- Coverage suggestions for untested code

#### 3. Clarity 📝
- Lines exceeding 120 characters
- Complex nested conditions
- Magic numbers without explanation
- Single-letter variable names (outside loops)
- TODO/FIXME comments

#### 4. Best Practices ✨
- Broad exception catching (`except:` or `except Exception:`)
- Using `print()` instead of proper logging
- Mutable default arguments in functions

#### 5. Performance ⚡
- Nested loops indicating O(n²) complexity
- Inefficient string concatenation in loops

## Example Output

When you submit a diff, you'll see findings like:

```
🔒 Security | Critical
📁 app.py:15
Hardcoded password detected - potential security risk

💡 Suggestion:
Move password to environment variables or a secure secrets management system.
Use os.environ.get("PASSWORD")

[Acknowledge] [Resolve]
```

## Testing

### Smoke Test Coverage

The test suite (`test_app.py`) demonstrates:

✅ Submit sample diff → receive ≥3 findings across ≥2 categories
✅ Verify specific messages mention function/variable names
✅ Test-coverage suggestions for code without tests
✅ Security notes for unsafe patterns
✅ Persist & reload reviews with state preservation
✅ Review completes in ≤6 seconds
✅ Validation errors for malformed diffs

Run tests:
```bash
pytest test_app.py -v -s
```

## Project Structure

```
Code-Review-Acceptance-Criteria/
├── app.py                 # Flask application & API
├── test_app.py           # Comprehensive test suite
├── requirements.txt      # Python dependencies
├── API.md               # API documentation
├── README.md            # This file
├── templates/
│   └── index.html       # Web interface
├── static/
│   ├── css/
│   │   └── style.css    # Styling
│   └── js/
│       └── app.js       # Frontend logic
├── code_reviews.db      # SQLite database (auto-created)
├── examples/            # Sample code (optional)
└── .code-review-criteria.yml  # Configuration (optional)
```

## Configuration

Set environment variables for production:

```bash
export DATABASE_URL="postgresql://user:pass@host/db"  # Default: SQLite
export SECRET_KEY="your-secret-key"                   # Default: dev key
export PORT=5000                                       # Default: 5000
```

## CI/CD Integration

### GitHub Actions

```yaml
name: Code Review

on: [pull_request]

jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Generate diff
        run: git diff origin/main...HEAD > pr.diff
      - name: Run review
        run: |
          pip install -r requirements.txt
          python -c "
          import requests, json
          with open('pr.diff') as f:
              diff = f.read()
          r = requests.post('http://your-server/api/reviews',
                           json={'diff': diff})
          findings = r.json()['findings']
          critical = [f for f in findings if f['severity'] == 'Critical']
          if critical:
              print(json.dumps(critical, indent=2))
              exit(1)
          "
```

### GitLab CI

```yaml
code_review:
  stage: test
  script:
    - git diff origin/main...HEAD > pr.diff
    - pip install requests
    - python review_script.py
```

## Performance

- **Analysis Speed**: Typical reviews complete in 2-5 seconds
- **Scalability**: Handles diffs up to 10,000 lines efficiently
- **Caching**: Identical diffs return cached results instantly
- **Database**: SQLite for simplicity, easily upgrades to PostgreSQL

## Limitations & Future Enhancements

### Current Limitations
- Pattern-based analysis (not full AST parsing)
- Python-focused patterns (JavaScript/TypeScript patterns coming soon)
- No integration with external CI systems yet

### Roadmap
- [ ] Machine learning model for smarter detection
- [ ] Support for more languages (JavaScript, TypeScript, Java, Go)
- [ ] GitHub/GitLab integration via webhooks
- [ ] VS Code extension
- [ ] Custom rule definitions
- [ ] Team collaboration features
- [ ] Historical trend analysis

## Contributing

Contributions welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

MIT License - See LICENSE file for details

## Support

- **Issues**: [GitHub Issues](https://github.com/KanaparthySaiSreekar/Code-Review-Acceptance-Criteria/issues)
- **Documentation**: [API.md](API.md)

## Acknowledgments

Built to streamline code reviews and maintain high code quality standards across development teams. Inspired by the need for fast, actionable feedback during the pull request process.

---

**Made with ❤️ for better code reviews**

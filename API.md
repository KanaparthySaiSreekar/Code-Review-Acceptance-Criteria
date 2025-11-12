# API Documentation

## Base URL

```
http://localhost:5000/api
```

## Endpoints

### 1. Create Review

Submit a diff for analysis and create a new code review.

**Endpoint:** `POST /api/reviews`

**Request Body:**
```json
{
  "diff": "git diff content..."
}
```

**Response:** `201 Created`
```json
{
  "review_id": 123,
  "findings": [
    {
      "id": 1,
      "review_id": 123,
      "category": "Security",
      "severity": "Critical",
      "file_path": "app.py",
      "line_start": 15,
      "line_end": 15,
      "message": "Hardcoded password detected - potential security risk",
      "suggestion": "Move password to environment variables...",
      "state": "open",
      "created_at": "2025-11-12T10:30:00"
    }
  ],
  "diff_hash": "abc123...",
  "cached": false
}
```

**Error Responses:**
- `400 Bad Request` - Missing or empty diff
- `500 Internal Server Error` - Processing error

---

### 2. Get Review

Retrieve a specific review and its findings.

**Endpoint:** `GET /api/reviews/{review_id}`

**Response:** `200 OK`
```json
{
  "review": {
    "id": 123,
    "diff_hash": "abc123...",
    "created_at": "2025-11-12T10:30:00",
    "status": "completed",
    "findings_count": 5
  },
  "findings": [...]
}
```

**Error Responses:**
- `404 Not Found` - Review does not exist

---

### 3. Get Findings (with filters)

Get findings for a review with optional filtering.

**Endpoint:** `GET /api/reviews/{review_id}/findings`

**Query Parameters:**
- `category` (optional): Filter by category (Security, Tests, Clarity, Best Practices, Performance)
- `severity` (optional): Filter by severity (Critical, Major, Minor)
- `state` (optional): Filter by state (open, acknowledged, resolved)

**Example:**
```
GET /api/reviews/123/findings?category=Security&severity=Critical
```

**Response:** `200 OK`
```json
{
  "findings": [...]
}
```

---

### 4. Update Finding State

Update the state of a specific finding.

**Endpoint:** `PUT /api/findings/{finding_id}/state`

**Request Body:**
```json
{
  "state": "acknowledged"
}
```

**Allowed States:**
- `open` - Finding not yet addressed
- `acknowledged` - Finding acknowledged by team
- `resolved` - Finding has been fixed

**Response:** `200 OK`
```json
{
  "finding": {
    "id": 1,
    "state": "acknowledged",
    ...
  }
}
```

**Error Responses:**
- `400 Bad Request` - Missing or invalid state
- `404 Not Found` - Finding does not exist

---

### 5. Get Categories

Get all available categories with their counts.

**Endpoint:** `GET /api/categories`

**Response:** `200 OK`
```json
{
  "categories": [
    {"name": "Security", "count": 15},
    {"name": "Tests", "count": 8},
    {"name": "Clarity", "count": 23}
  ]
}
```

---

### 6. Health Check

Check if the API is running.

**Endpoint:** `GET /api/health`

**Response:** `200 OK`
```json
{
  "status": "healthy",
  "version": "1.0.0"
}
```

---

## Data Models

### Finding Object

```json
{
  "id": 1,
  "review_id": 123,
  "category": "Security | Tests | Clarity | Best Practices | Performance",
  "severity": "Critical | Major | Minor",
  "file_path": "path/to/file.py",
  "line_start": 15,
  "line_end": 18,
  "message": "Description of the issue",
  "suggestion": "Recommended fix",
  "state": "open | acknowledged | resolved",
  "created_at": "2025-11-12T10:30:00"
}
```

### Review Object

```json
{
  "id": 123,
  "diff_hash": "sha256 hash of diff",
  "created_at": "2025-11-12T10:30:00",
  "status": "completed",
  "findings_count": 5
}
```

---

## Categories

The system analyzes code across five main categories:

### 1. **Clarity**
- Long lines (>120 characters)
- Complex nested conditions
- Magic numbers
- Poor variable names
- TODO/FIXME comments

### 2. **Tests**
- Missing test coverage
- Test quality issues
- Missing assertions

### 3. **Security**
- SQL injection vulnerabilities
- Hardcoded secrets
- Unsafe eval/exec usage
- Unsafe file operations
- Missing input validation

### 4. **Best Practices**
- Broad exception catching
- Using print() instead of logging
- Mutable default arguments

### 5. **Performance**
- Nested loops
- Inefficient string concatenation

---

## Severity Levels

- **Critical**: Must be fixed immediately (e.g., security vulnerabilities)
- **Major**: Important but not urgent (e.g., missing tests, linting errors)
- **Minor**: Nice to have fixes (e.g., missing docstrings, formatting)

---

## Example Usage

### Python
```python
import requests

# Submit a review
response = requests.post('http://localhost:5000/api/reviews', json={
    'diff': open('my.diff').read()
})
review = response.json()
print(f"Found {len(review['findings'])} issues")

# Update finding state
requests.put(f"http://localhost:5000/api/findings/{review['findings'][0]['id']}/state", json={
    'state': 'acknowledged'
})
```

### JavaScript
```javascript
// Submit a review
const response = await fetch('http://localhost:5000/api/reviews', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ diff: diffContent })
});
const review = await response.json();

// Filter findings
const securityFindings = await fetch(
    `http://localhost:5000/api/reviews/${review.review_id}/findings?category=Security`
);
```

### cURL
```bash
# Submit review
curl -X POST http://localhost:5000/api/reviews \
  -H "Content-Type: application/json" \
  -d '{"diff": "diff --git a/app.py..."}'

# Get findings
curl http://localhost:5000/api/reviews/123/findings?severity=Critical

# Update state
curl -X PUT http://localhost:5000/api/findings/1/state \
  -H "Content-Type: application/json" \
  -d '{"state": "resolved"}'
```

---

## Error Handling

All errors follow this format:

```json
{
  "error": "Human-readable error message"
}
```

Common HTTP status codes:
- `200 OK` - Success
- `201 Created` - Resource created
- `400 Bad Request` - Invalid input
- `404 Not Found` - Resource not found
- `500 Internal Server Error` - Server error

---

## Rate Limiting

Currently no rate limiting is enforced in development mode. In production, implement rate limiting based on your requirements.

---

## CORS

CORS is enabled for all origins in development mode. Configure appropriately for production use.

"""
AI-Powered Code Review System
Main Flask application for analyzing PR diffs and generating code review findings
"""

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os
import re
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
import hashlib

app = Flask(__name__)
CORS(app)

# Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///code_reviews.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

db = SQLAlchemy(app)


# ==================== Database Models ====================

class Review(db.Model):
    """Stores code review metadata"""
    id = db.Column(db.Integer, primary_key=True)
    diff_hash = db.Column(db.String(64), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='completed')
    findings = db.relationship('Finding', backref='review', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'diff_hash': self.diff_hash,
            'created_at': self.created_at.isoformat(),
            'status': self.status,
            'findings_count': len(self.findings)
        }


class Finding(db.Model):
    """Stores individual code review findings"""
    id = db.Column(db.Integer, primary_key=True)
    review_id = db.Column(db.Integer, db.ForeignKey('review.id'), nullable=False)
    category = db.Column(db.String(50), nullable=False)  # Clarity, Tests, Security, etc.
    severity = db.Column(db.String(20), nullable=False)  # Minor, Major, Critical
    file_path = db.Column(db.String(500), nullable=False)
    line_start = db.Column(db.Integer)
    line_end = db.Column(db.Integer)
    message = db.Column(db.Text, nullable=False)
    suggestion = db.Column(db.Text)
    state = db.Column(db.String(20), default='open')  # open, acknowledged, resolved
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'review_id': self.review_id,
            'category': self.category,
            'severity': self.severity,
            'file_path': self.file_path,
            'line_start': self.line_start,
            'line_end': self.line_end,
            'message': self.message,
            'suggestion': self.suggestion,
            'state': self.state,
            'created_at': self.created_at.isoformat()
        }


# ==================== AI Review Engine ====================

class CodeReviewAnalyzer:
    """AI-powered code review analysis engine"""

    def analyze_diff(self, diff_content: str) -> List[Dict]:
        """
        Analyze a diff and generate findings

        Args:
            diff_content: Git diff content

        Returns:
            List of findings with category, severity, location, message, and suggestion
        """
        findings = []

        # Parse the diff
        diff_files = self._parse_diff(diff_content)

        for file_data in diff_files:
            # Run various analyzers
            findings.extend(self._analyze_clarity(file_data))
            findings.extend(self._analyze_tests(file_data, diff_files))
            findings.extend(self._analyze_security(file_data))
            findings.extend(self._analyze_best_practices(file_data))
            findings.extend(self._analyze_performance(file_data))

        return findings

    def _parse_diff(self, diff_content: str) -> List[Dict]:
        """Parse unified diff format into structured data"""
        files = []
        current_file = None

        lines = diff_content.split('\n')
        i = 0

        while i < len(lines):
            line = lines[i]

            # New file header
            if line.startswith('diff --git'):
                if current_file:
                    files.append(current_file)
                current_file = {
                    'path': '',
                    'old_path': '',
                    'new_path': '',
                    'changes': [],
                    'additions': [],
                    'deletions': []
                }

            # File paths
            elif line.startswith('--- '):
                if current_file:
                    current_file['old_path'] = line[4:].strip()
            elif line.startswith('+++ '):
                if current_file:
                    current_file['new_path'] = line[4:].strip()
                    current_file['path'] = current_file['new_path'].replace('b/', '')

            # Chunk header
            elif line.startswith('@@'):
                match = re.match(r'@@ -(\d+),?\d* \+(\d+),?\d* @@', line)
                if match and current_file:
                    current_file['line_number'] = int(match.group(2))

            # Content lines
            elif current_file:
                if line.startswith('+') and not line.startswith('+++'):
                    current_file['additions'].append({
                        'line': current_file.get('line_number', 0),
                        'content': line[1:]
                    })
                    current_file['changes'].append({
                        'type': 'addition',
                        'line': current_file.get('line_number', 0),
                        'content': line[1:]
                    })
                    current_file['line_number'] = current_file.get('line_number', 0) + 1
                elif line.startswith('-') and not line.startswith('---'):
                    current_file['deletions'].append({
                        'line': current_file.get('line_number', 0),
                        'content': line[1:]
                    })
                    current_file['changes'].append({
                        'type': 'deletion',
                        'line': current_file.get('line_number', 0),
                        'content': line[1:]
                    })

            i += 1

        if current_file:
            files.append(current_file)

        return files

    def _analyze_clarity(self, file_data: Dict) -> List[Dict]:
        """Analyze code clarity issues"""
        findings = []

        for change in file_data['additions']:
            content = change['content']
            line = change['line']

            # Check for long lines
            if len(content) > 120:
                findings.append({
                    'category': 'Clarity',
                    'severity': 'Minor',
                    'file_path': file_data['path'],
                    'line_start': line,
                    'line_end': line,
                    'message': f'Line exceeds 120 characters ({len(content)} chars), reducing readability',
                    'suggestion': 'Consider breaking this line into multiple lines or extracting complex expressions into well-named variables'
                })

            # Check for complex nested conditions
            if content.count('if') + content.count('and') + content.count('or') > 3:
                findings.append({
                    'category': 'Clarity',
                    'severity': 'Major',
                    'file_path': file_data['path'],
                    'line_start': line,
                    'line_end': line,
                    'message': 'Complex nested conditions detected, making logic difficult to follow',
                    'suggestion': 'Extract conditions into well-named boolean variables or separate functions to improve readability'
                })

            # Check for magic numbers
            magic_numbers = re.findall(r'\b(?<![\w.])((?!0|1|2|10|100|1000)\d+)\b(?![\w.])', content)
            if magic_numbers and not re.search(r'^\s*(#|//|/\*)', content):
                findings.append({
                    'category': 'Clarity',
                    'severity': 'Minor',
                    'file_path': file_data['path'],
                    'line_start': line,
                    'line_end': line,
                    'message': f'Magic number(s) {", ".join(set(magic_numbers))} found without explanation',
                    'suggestion': 'Replace magic numbers with named constants that explain their purpose (e.g., MAX_RETRIES = 3)'
                })

            # Check for TODO/FIXME comments
            if 'TODO' in content or 'FIXME' in content:
                findings.append({
                    'category': 'Clarity',
                    'severity': 'Minor',
                    'file_path': file_data['path'],
                    'line_start': line,
                    'line_end': line,
                    'message': 'TODO/FIXME comment found indicating incomplete work',
                    'suggestion': 'Consider completing this work or creating a tracked issue instead of leaving inline comments'
                })

            # Check for poor variable names
            short_vars = re.findall(r'\b([a-z])\s*=', content)
            if short_vars and not any(common in content for common in ['for ', 'lambda']):
                findings.append({
                    'category': 'Clarity',
                    'severity': 'Minor',
                    'file_path': file_data['path'],
                    'line_start': line,
                    'line_end': line,
                    'message': f'Single-letter variable name(s) {", ".join(set(short_vars))} reduce code clarity',
                    'suggestion': 'Use descriptive variable names that convey meaning (e.g., "count" instead of "c", "index" instead of "i" outside loops)'
                })

        return findings

    def _analyze_tests(self, file_data: Dict, all_files: List[Dict]) -> List[Dict]:
        """Analyze testing coverage and quality"""
        findings = []

        # Check if this is a test file
        is_test_file = any(pattern in file_data['path'] for pattern in ['test_', '_test.', 'tests/'])

        # If source code file, check for corresponding test
        if not is_test_file and any(file_data['path'].endswith(ext) for ext in ['.py', '.js', '.ts', '.java']):
            # Check if there are test files in the changeset
            test_files = [f for f in all_files if any(p in f['path'] for p in ['test_', '_test.', 'tests/'])]

            if not test_files and len(file_data['additions']) > 10:
                findings.append({
                    'category': 'Tests',
                    'severity': 'Critical',
                    'file_path': file_data['path'],
                    'line_start': file_data['additions'][0]['line'] if file_data['additions'] else 1,
                    'line_end': file_data['additions'][-1]['line'] if file_data['additions'] else 1,
                    'message': 'New code added without corresponding test coverage',
                    'suggestion': f'Add unit tests in a corresponding test file (e.g., test_{os.path.basename(file_data["path"])}) to verify the new functionality'
                })

        # Analyze test quality
        if is_test_file:
            has_assertions = False
            test_functions = []

            for change in file_data['additions']:
                content = change['content']

                # Find test functions
                test_match = re.search(r'def (test_\w+)', content)
                if test_match:
                    test_functions.append(test_match.group(1))

                # Check for assertions
                if any(keyword in content for keyword in ['assert', 'expect', 'should', 'verify']):
                    has_assertions = True

            if test_functions and not has_assertions:
                findings.append({
                    'category': 'Tests',
                    'severity': 'Major',
                    'file_path': file_data['path'],
                    'line_start': file_data['additions'][0]['line'] if file_data['additions'] else 1,
                    'line_end': file_data['additions'][-1]['line'] if file_data['additions'] else 1,
                    'message': f'Test functions {", ".join(test_functions)} defined but no assertions found',
                    'suggestion': 'Add assertions to verify expected behavior (e.g., assert result == expected_value)'
                })

        return findings

    def _analyze_security(self, file_data: Dict) -> List[Dict]:
        """Analyze security vulnerabilities"""
        findings = []

        for change in file_data['additions']:
            content = change['content']
            line = change['line']

            # SQL Injection risk
            if re.search(r'(execute|cursor|query)\s*\([^)]*["\'].*\s*\+\s*', content):
                findings.append({
                    'category': 'Security',
                    'severity': 'Critical',
                    'file_path': file_data['path'],
                    'line_start': line,
                    'line_end': line,
                    'message': 'Potential SQL injection vulnerability: string concatenation in query',
                    'suggestion': 'Use parameterized queries or prepared statements. Example: cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))'
                })

            # Hardcoded secrets
            secret_patterns = [
                (r'password\s*=\s*["\'][^"\']{8,}["\']', 'password'),
                (r'api[_-]?key\s*=\s*["\'][^"\']{8,}["\']', 'API key'),
                (r'secret\s*=\s*["\'][^"\']{8,}["\']', 'secret'),
                (r'token\s*=\s*["\'][^"\']{8,}["\']', 'token'),
            ]

            for pattern, secret_type in secret_patterns:
                if re.search(pattern, content, re.IGNORECASE):
                    findings.append({
                        'category': 'Security',
                        'severity': 'Critical',
                        'file_path': file_data['path'],
                        'line_start': line,
                        'line_end': line,
                        'message': f'Hardcoded {secret_type} detected - potential security risk',
                        'suggestion': f'Move {secret_type} to environment variables or a secure secrets management system. Use os.environ.get("{secret_type.upper().replace(" ", "_")}")'
                    })

            # Unsafe eval/exec
            if re.search(r'\beval\s*\(|\bexec\s*\(', content):
                findings.append({
                    'category': 'Security',
                    'severity': 'Critical',
                    'file_path': file_data['path'],
                    'line_start': line,
                    'line_end': line,
                    'message': 'Use of eval() or exec() with potentially untrusted input',
                    'suggestion': 'Avoid eval/exec with user input. Use safer alternatives like ast.literal_eval() for data or implement a whitelist of allowed operations'
                })

            # Unsafe file operations
            if re.search(r'open\s*\([^)]*input|open\s*\([^)]*request', content):
                findings.append({
                    'category': 'Security',
                    'severity': 'Major',
                    'file_path': file_data['path'],
                    'line_start': line,
                    'line_end': line,
                    'message': 'File operation with unsanitized user input may lead to path traversal',
                    'suggestion': 'Validate and sanitize file paths. Use os.path.basename() to extract filename and validate against a whitelist of allowed paths'
                })

            # Missing input validation
            if 'request.' in content and 'validate' not in content.lower() and 'sanitize' not in content.lower():
                findings.append({
                    'category': 'Security',
                    'severity': 'Major',
                    'file_path': file_data['path'],
                    'line_start': line,
                    'line_end': line,
                    'message': 'User input from request without apparent validation',
                    'suggestion': 'Add input validation to prevent injection attacks. Validate data types, ranges, and formats before processing'
                })

        return findings

    def _analyze_best_practices(self, file_data: Dict) -> List[Dict]:
        """Analyze code best practices"""
        findings = []

        for change in file_data['additions']:
            content = change['content']
            line = change['line']

            # Check for broad exception catching
            if re.search(r'except\s*:', content) or re.search(r'except\s+Exception\s*:', content):
                findings.append({
                    'category': 'Best Practices',
                    'severity': 'Major',
                    'file_path': file_data['path'],
                    'line_start': line,
                    'line_end': line,
                    'message': 'Catching broad exceptions may hide unexpected errors',
                    'suggestion': 'Catch specific exception types (e.g., except ValueError, KeyError) to handle known error cases while letting unexpected errors surface'
                })

            # Check for print statements (should use logging)
            if re.search(r'\bprint\s*\(', content) and not re.search(r'^\s*(#|//)', content):
                findings.append({
                    'category': 'Best Practices',
                    'severity': 'Minor',
                    'file_path': file_data['path'],
                    'line_start': line,
                    'line_end': line,
                    'message': 'Using print() instead of proper logging',
                    'suggestion': 'Replace print() with logging module for better production debugging: logger.info(), logger.error(), etc.'
                })

            # Check for mutable default arguments
            if re.search(r'def\s+\w+\s*\([^)]*=\s*\[\]|\bdef\s+\w+\s*\([^)]*=\s*\{\}', content):
                findings.append({
                    'category': 'Best Practices',
                    'severity': 'Major',
                    'file_path': file_data['path'],
                    'line_start': line,
                    'line_end': line,
                    'message': 'Mutable default argument detected - can cause unexpected behavior',
                    'suggestion': 'Use None as default and initialize in function body: def func(items=None): items = items if items is not None else []'
                })

        return findings

    def _analyze_performance(self, file_data: Dict) -> List[Dict]:
        """Analyze potential performance issues"""
        findings = []

        for change in file_data['additions']:
            content = change['content']
            line = change['line']

            # Check for nested loops
            if content.count('for ') > 1 or (content.count('for ') > 0 and content.count('while ') > 0):
                findings.append({
                    'category': 'Performance',
                    'severity': 'Minor',
                    'file_path': file_data['path'],
                    'line_start': line,
                    'line_end': line,
                    'message': 'Nested loops detected - may have O(n²) or worse complexity',
                    'suggestion': 'Consider using dictionary lookups, sets, or algorithmic optimizations to reduce time complexity'
                })

            # Check for repeated string concatenation in loops
            if 'for ' in content and '+=' in content and 'str' in content.lower():
                findings.append({
                    'category': 'Performance',
                    'severity': 'Minor',
                    'file_path': file_data['path'],
                    'line_start': line,
                    'line_end': line,
                    'message': 'String concatenation in loop is inefficient for large datasets',
                    'suggestion': 'Use list.append() and "".join(list) or str.format() for better performance'
                })

        return findings


# ==================== API Routes ====================

analyzer = CodeReviewAnalyzer()


@app.route('/')
def index():
    """Serve the main application page"""
    return render_template('index.html')


@app.route('/api/reviews', methods=['POST'])
def create_review():
    """
    Create a new code review from a diff

    Expected JSON:
    {
        "diff": "git diff content..."
    }

    Returns:
    {
        "review_id": 123,
        "findings": [...],
        "diff_hash": "abc123..."
    }
    """
    try:
        data = request.get_json()

        if not data or 'diff' not in data:
            return jsonify({'error': 'Missing diff content'}), 400

        diff_content = data['diff']

        # Validate diff format
        if not diff_content.strip():
            return jsonify({'error': 'Empty diff provided'}), 400

        # Calculate diff hash
        diff_hash = hashlib.sha256(diff_content.encode()).hexdigest()

        # Check if review already exists
        existing_review = Review.query.filter_by(diff_hash=diff_hash).first()
        if existing_review:
            findings = [f.to_dict() for f in existing_review.findings]
            return jsonify({
                'review_id': existing_review.id,
                'findings': findings,
                'diff_hash': diff_hash,
                'cached': True
            })

        # Analyze the diff
        findings_data = analyzer.analyze_diff(diff_content)

        # Create review record
        review = Review(diff_hash=diff_hash)
        db.session.add(review)
        db.session.flush()

        # Create finding records
        findings = []
        for finding_data in findings_data:
            finding = Finding(
                review_id=review.id,
                category=finding_data['category'],
                severity=finding_data['severity'],
                file_path=finding_data['file_path'],
                line_start=finding_data.get('line_start'),
                line_end=finding_data.get('line_end'),
                message=finding_data['message'],
                suggestion=finding_data.get('suggestion')
            )
            db.session.add(finding)
            findings.append(finding)

        db.session.commit()

        return jsonify({
            'review_id': review.id,
            'findings': [f.to_dict() for f in findings],
            'diff_hash': diff_hash,
            'cached': False
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@app.route('/api/reviews/<int:review_id>', methods=['GET'])
def get_review(review_id):
    """Get a specific review and its findings"""
    review = Review.query.get_or_404(review_id)
    findings = [f.to_dict() for f in review.findings]

    return jsonify({
        'review': review.to_dict(),
        'findings': findings
    })


@app.route('/api/reviews/<int:review_id>/findings', methods=['GET'])
def get_findings(review_id):
    """
    Get findings for a review with optional filtering

    Query parameters:
    - category: Filter by category (Clarity, Tests, Security, etc.)
    - severity: Filter by severity (Minor, Major, Critical)
    - state: Filter by state (open, acknowledged, resolved)
    """
    review = Review.query.get_or_404(review_id)

    query = Finding.query.filter_by(review_id=review_id)

    # Apply filters
    category = request.args.get('category')
    if category:
        query = query.filter_by(category=category)

    severity = request.args.get('severity')
    if severity:
        query = query.filter_by(severity=severity)

    state = request.args.get('state')
    if state:
        query = query.filter_by(state=state)

    findings = query.all()

    return jsonify({
        'findings': [f.to_dict() for f in findings]
    })


@app.route('/api/findings/<int:finding_id>/state', methods=['PUT'])
def update_finding_state(finding_id):
    """
    Update the state of a finding

    Expected JSON:
    {
        "state": "acknowledged" | "resolved" | "open"
    }
    """
    finding = Finding.query.get_or_404(finding_id)

    data = request.get_json()
    if not data or 'state' not in data:
        return jsonify({'error': 'Missing state field'}), 400

    new_state = data['state']
    if new_state not in ['open', 'acknowledged', 'resolved']:
        return jsonify({'error': 'Invalid state value'}), 400

    finding.state = new_state
    db.session.commit()

    return jsonify({
        'finding': finding.to_dict()
    })


@app.route('/api/categories', methods=['GET'])
def get_categories():
    """Get all available categories with counts"""
    categories = db.session.query(
        Finding.category,
        db.func.count(Finding.id).label('count')
    ).group_by(Finding.category).all()

    return jsonify({
        'categories': [{'name': cat, 'count': count} for cat, count in categories]
    })


@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'version': '1.0.0'})


# ==================== Initialize Database ====================

with app.app_context():
    db.create_all()


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)

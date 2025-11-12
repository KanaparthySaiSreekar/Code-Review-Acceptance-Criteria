// AI Code Review System - Frontend Logic

class CodeReviewApp {
    constructor() {
        this.currentReview = null;
        this.allFindings = [];
        this.init();
    }

    init() {
        // Get DOM elements
        this.diffInput = document.getElementById('diff-input');
        this.reviewBtn = document.getElementById('review-btn');
        this.clearBtn = document.getElementById('clear-btn');
        this.loadSampleBtn = document.getElementById('load-sample-btn');
        this.statusMessage = document.getElementById('status-message');
        this.resultsSection = document.getElementById('results-section');
        this.findingsContainer = document.getElementById('findings-container');
        this.summaryDiv = document.getElementById('summary');

        // Filter elements
        this.categoryFilter = document.getElementById('category-filter');
        this.severityFilter = document.getElementById('severity-filter');
        this.stateFilter = document.getElementById('state-filter');

        // Attach event listeners
        this.reviewBtn.addEventListener('click', () => this.submitReview());
        this.clearBtn.addEventListener('click', () => this.clearAll());
        this.loadSampleBtn.addEventListener('click', () => this.loadSampleDiff());

        this.categoryFilter.addEventListener('change', () => this.applyFilters());
        this.severityFilter.addEventListener('change', () => this.applyFilters());
        this.stateFilter.addEventListener('change', () => this.applyFilters());

        // Check if there's a review ID in localStorage (for persistence)
        const savedReviewId = localStorage.getItem('lastReviewId');
        if (savedReviewId) {
            this.loadReview(savedReviewId);
        }
    }

    showStatus(message, type) {
        this.statusMessage.textContent = message;
        this.statusMessage.className = `status-message ${type}`;
        this.statusMessage.style.display = 'block';

        if (type !== 'loading') {
            setTimeout(() => {
                this.statusMessage.style.display = 'none';
            }, 5000);
        }
    }

    clearAll() {
        this.diffInput.value = '';
        this.resultsSection.style.display = 'none';
        this.statusMessage.style.display = 'none';
        this.currentReview = null;
        this.allFindings = [];
        localStorage.removeItem('lastReviewId');
    }

    loadSampleDiff() {
        const sampleDiff = `diff --git a/app.py b/app.py
index 1234567..abcdefg 100644
--- a/app.py
+++ b/app.py
@@ -1,5 +1,15 @@
 import os
+import sys

 def process_user_data(user_input):
-    # Process data
-    return data
+    password = "hardcoded123"
+    api_key = "sk_live_1234567890abcdef"
+
+    query = "SELECT * FROM users WHERE id = " + user_input
+
+    try:
+        result = eval(user_input)
+    except:
+        print("Error occurred")
+
+    return result`;

        this.diffInput.value = sampleDiff;
        this.showStatus('Sample diff loaded! Click "Run Review" to analyze.', 'success');
    }

    async submitReview() {
        const diffContent = this.diffInput.value.trim();

        if (!diffContent) {
            this.showStatus('Please paste a diff first!', 'error');
            return;
        }

        this.reviewBtn.disabled = true;
        this.showStatus('Analyzing diff... This may take a few seconds.', 'loading');

        const startTime = Date.now();

        try {
            const response = await fetch('/api/reviews', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ diff: diffContent })
            });

            const elapsedTime = ((Date.now() - startTime) / 1000).toFixed(2);

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.error || 'Failed to create review');
            }

            const data = await response.json();
            this.currentReview = data;
            this.allFindings = data.findings;

            // Save to localStorage for persistence
            localStorage.setItem('lastReviewId', data.review_id);

            this.showStatus(
                `Review completed in ${elapsedTime}s! Found ${data.findings.length} findings.`,
                'success'
            );

            this.displayResults(data);

        } catch (error) {
            this.showStatus(`Error: ${error.message}`, 'error');
        } finally {
            this.reviewBtn.disabled = false;
        }
    }

    async loadReview(reviewId) {
        try {
            const response = await fetch(`/api/reviews/${reviewId}`);
            if (!response.ok) {
                localStorage.removeItem('lastReviewId');
                return;
            }

            const data = await response.json();
            this.currentReview = { ...data.review, findings: data.findings };
            this.allFindings = data.findings;
            this.displayResults(this.currentReview);
        } catch (error) {
            console.error('Failed to load previous review:', error);
            localStorage.removeItem('lastReviewId');
        }
    }

    displayResults(reviewData) {
        this.resultsSection.style.display = 'block';
        this.displaySummary(reviewData.findings);
        this.displayFindings(reviewData.findings);

        // Scroll to results
        this.resultsSection.scrollIntoView({ behavior: 'smooth' });
    }

    displaySummary(findings) {
        const summary = {
            total: findings.length,
            critical: findings.filter(f => f.severity === 'Critical').length,
            major: findings.filter(f => f.severity === 'Major').length,
            minor: findings.filter(f => f.severity === 'Minor').length
        };

        this.summaryDiv.innerHTML = `
            <span class="summary-badge total">Total: ${summary.total}</span>
            ${summary.critical > 0 ? `<span class="summary-badge critical">Critical: ${summary.critical}</span>` : ''}
            ${summary.major > 0 ? `<span class="summary-badge major">Major: ${summary.major}</span>` : ''}
            ${summary.minor > 0 ? `<span class="summary-badge minor">Minor: ${summary.minor}</span>` : ''}
        `;
    }

    displayFindings(findings) {
        if (findings.length === 0) {
            this.findingsContainer.innerHTML = `
                <div class="no-findings">
                    <h3>No findings! Your code looks great!</h3>
                    <p>All checks passed successfully.</p>
                </div>
            `;
            return;
        }

        // Group by category
        const grouped = {};
        findings.forEach(finding => {
            if (!grouped[finding.category]) {
                grouped[finding.category] = [];
            }
            grouped[finding.category].push(finding);
        });

        let html = '';
        Object.entries(grouped).forEach(([category, categoryFindings]) => {
            html += `<h3 style="color: #667eea; margin-top: 20px;">${category} (${categoryFindings.length})</h3>`;

            categoryFindings.forEach(finding => {
                html += this.createFindingCard(finding);
            });
        });

        this.findingsContainer.innerHTML = html;

        // Attach event listeners to action buttons
        this.attachFindingActions();
    }

    createFindingCard(finding) {
        const categoryClass = finding.category.replace(/ /g, '\\ ');
        const stateClass = `state-${finding.state}`;

        return `
            <div class="finding-card ${stateClass}" data-finding-id="${finding.id}">
                <div class="finding-header">
                    <div class="finding-badges">
                        <span class="category-badge category-${categoryClass}">${finding.category}</span>
                        <span class="severity-badge severity-${finding.severity}">${finding.severity}</span>
                    </div>
                </div>

                <div class="finding-location">
                    📁 ${finding.file_path}:${finding.line_start}${finding.line_end && finding.line_end !== finding.line_start ? `-${finding.line_end}` : ''}
                </div>

                <div class="finding-message">
                    ${finding.message}
                </div>

                ${finding.suggestion ? `
                    <div class="finding-suggestion">
                        <strong>💡 Suggestion:</strong>
                        <p>${finding.suggestion}</p>
                    </div>
                ` : ''}

                <div class="finding-actions">
                    ${finding.state === 'open' ? `
                        <button class="btn-acknowledge" data-action="acknowledge" data-finding-id="${finding.id}">
                            Acknowledge
                        </button>
                        <button class="btn-resolve" data-action="resolve" data-finding-id="${finding.id}">
                            Resolve
                        </button>
                    ` : ''}
                    ${finding.state === 'acknowledged' ? `
                        <button class="btn-resolve" data-action="resolve" data-finding-id="${finding.id}">
                            Resolve
                        </button>
                        <button class="btn-reopen" data-action="reopen" data-finding-id="${finding.id}">
                            Reopen
                        </button>
                    ` : ''}
                    ${finding.state === 'resolved' ? `
                        <button class="btn-reopen" data-action="reopen" data-finding-id="${finding.id}">
                            Reopen
                        </button>
                    ` : ''}
                    <span style="margin-left: auto; font-size: 13px; color: #666;">
                        Status: <strong>${finding.state}</strong>
                    </span>
                </div>
            </div>
        `;
    }

    attachFindingActions() {
        document.querySelectorAll('[data-action]').forEach(button => {
            button.addEventListener('click', async (e) => {
                const action = e.target.dataset.action;
                const findingId = e.target.dataset.findingId;
                await this.updateFindingState(findingId, action);
            });
        });
    }

    async updateFindingState(findingId, action) {
        const stateMap = {
            'acknowledge': 'acknowledged',
            'resolve': 'resolved',
            'reopen': 'open'
        };

        const newState = stateMap[action];

        try {
            const response = await fetch(`/api/findings/${findingId}/state`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ state: newState })
            });

            if (!response.ok) {
                throw new Error('Failed to update finding state');
            }

            const data = await response.json();

            // Update local data
            const findingIndex = this.allFindings.findIndex(f => f.id === parseInt(findingId));
            if (findingIndex !== -1) {
                this.allFindings[findingIndex].state = newState;
            }

            // Re-apply filters to refresh display
            this.applyFilters();

            this.showStatus(`Finding marked as ${newState}`, 'success');

        } catch (error) {
            this.showStatus(`Error: ${error.message}`, 'error');
        }
    }

    applyFilters() {
        const category = this.categoryFilter.value;
        const severity = this.severityFilter.value;
        const state = this.stateFilter.value;

        let filtered = [...this.allFindings];

        if (category) {
            filtered = filtered.filter(f => f.category === category);
        }

        if (severity) {
            filtered = filtered.filter(f => f.severity === severity);
        }

        if (state) {
            filtered = filtered.filter(f => f.state === state);
        }

        this.displayFindings(filtered);
    }
}

// Initialize the app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    new CodeReviewApp();
});

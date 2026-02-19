/* ===== JobAssistAI — Client-side JavaScript ===== */

/**
 * Show a toast notification.
 * @param {string} message - The message to display.
 * @param {string} type - One of: success, error, info, warning.
 * @param {number} duration - Auto-dismiss in ms (default: 4000).
 */
function showToast(message, type = 'info', duration = 4000) {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(() => {
        toast.classList.add('removing');
        setTimeout(() => toast.remove(), 300);
    }, duration);
}


/**
 * Trigger job fetching from all configured sources.
 */
async function fetchJobs() {
    showToast('Fetching jobs from all sources...', 'info', 8000);

    try {
        const resp = await fetch('/api/jobs/fetch', { method: 'POST' });
        if (!resp.ok) throw new Error('Fetch failed');

        const data = await resp.json();
        const total = (data.results?.greenhouse || 0) + (data.results?.lever || 0);
        const skipped = data.results?.duplicates_skipped || 0;

        showToast(
            `Found ${total} new jobs! (${skipped} duplicates skipped)`,
            total > 0 ? 'success' : 'info'
        );

        if (total > 0) {
            setTimeout(() => location.reload(), 1500);
        }
    } catch (err) {
        showToast('Failed to fetch jobs: ' + err.message, 'error');
    }
}


/**
 * Trigger AI matching for all unscored jobs.
 */
async function matchJobs() {
    showToast('Running AI matching... This may take a while.', 'info', 60000);

    try {
        const resp = await fetch('/api/ai/match', { method: 'POST' });
        if (!resp.ok) {
            let detail = `HTTP ${resp.status}`;
            try {
                const err = await resp.json();
                detail = err.detail || detail;
            } catch (_) {
                detail = await resp.text() || detail;
            }
            throw new Error(detail);
        }

        const data = await resp.json();
        showToast(`Scored ${data.scored} of ${data.total} jobs!`, 'success');
        setTimeout(() => location.reload(), 1500);
    } catch (err) {
        showToast('Matching failed: ' + err.message, 'error');
    }
}


/**
 * Save a job as an application.
 * @param {number} jobId - The job ID to save.
 */
async function saveJob(jobId) {
    try {
        const resp = await fetch('/api/applications', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ job_id: jobId }),
        });

        if (!resp.ok) {
            const err = await resp.json();
            throw new Error(err.detail || 'Save failed');
        }

        showToast('Job saved to applications!', 'success');
    } catch (err) {
        showToast('Failed: ' + err.message, 'error');
    }
}


/**
 * Generate a tailored resume for a job.
 * @param {number} jobId - The job ID.
 */
async function tailorResume(jobId) {
    showToast('Generating tailored resume with AI...', 'info', 15000);

    try {
        const resp = await fetch(`/api/ai/tailor/${jobId}`, { method: 'POST' });
        if (!resp.ok) {
            const err = await resp.json();
            throw new Error(err.detail || 'Tailoring failed');
        }

        showToast('Tailored resume generated! Reloading...', 'success');
        setTimeout(() => location.reload(), 1500);
    } catch (err) {
        showToast('Failed: ' + err.message, 'error');
    }
}


/**
 * Generate a cover letter for a job.
 * @param {number} jobId - The job ID.
 */
async function generateCoverLetter(jobId) {
    showToast('Generating cover letter...', 'info', 10000);

    try {
        const resp = await fetch(`/api/ai/cover-letter/${jobId}`, { method: 'POST' });
        if (!resp.ok) {
            const err = await resp.json();
            throw new Error(err.detail || 'Generation failed');
        }

        showToast('Cover letter generated! Reloading...', 'success');
        setTimeout(() => location.reload(), 1500);
    } catch (err) {
        showToast('Failed: ' + err.message, 'error');
    }
}

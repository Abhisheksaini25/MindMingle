/**
 * MindMingle — Timer Logic
 * Handles quiz/section/question timers with server-synced start time.
 * Auto-submits when timer expires.
 */

class QuizTimer {
    constructor(options = {}) {
        this.displayEl = document.getElementById(options.displayId || 'timer-display');
        this.totalSeconds = options.totalSeconds || 0;
        this.remainingSeconds = this.totalSeconds;
        this.onExpire = options.onExpire || null;
        this.warningThreshold = options.warningThreshold || 300; // 5 minutes
        this.dangerThreshold = options.dangerThreshold || 60;   // 1 minute
        this.interval = null;
        this.startTime = null;
        this.serverStartTime = options.serverStartTime || null;

        // If server start time provided, calculate remaining
        if (this.serverStartTime) {
            const elapsed = Math.floor((Date.now() - new Date(this.serverStartTime).getTime()) / 1000);
            this.remainingSeconds = Math.max(0, this.totalSeconds - elapsed);
        }
    }

    start() {
        if (this.totalSeconds <= 0) return;

        this.startTime = Date.now();
        this.updateDisplay();

        this.interval = setInterval(() => {
            this.remainingSeconds--;

            if (this.remainingSeconds <= 0) {
                this.remainingSeconds = 0;
                this.stop();
                this.updateDisplay();
                if (this.onExpire) this.onExpire();
                return;
            }

            this.updateDisplay();
        }, 1000);
    }

    stop() {
        if (this.interval) {
            clearInterval(this.interval);
            this.interval = null;
        }
    }

    updateDisplay() {
        if (!this.displayEl) return;

        const hours = Math.floor(this.remainingSeconds / 3600);
        const minutes = Math.floor((this.remainingSeconds % 3600) / 60);
        const seconds = this.remainingSeconds % 60;

        let timeStr;
        if (hours > 0) {
            timeStr = `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
        } else {
            timeStr = `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
        }

        this.displayEl.textContent = `⏱ ${timeStr}`;

        // Update styling based on remaining time
        this.displayEl.classList.remove('warning', 'danger');
        if (this.remainingSeconds <= this.dangerThreshold) {
            this.displayEl.classList.add('danger');
        } else if (this.remainingSeconds <= this.warningThreshold) {
            this.displayEl.classList.add('warning');
        }
    }

    getElapsed() {
        if (!this.startTime) return 0;
        return Math.floor((Date.now() - this.startTime) / 1000);
    }

    getRemaining() {
        return this.remainingSeconds;
    }
}

// Make globally available
window.QuizTimer = QuizTimer;

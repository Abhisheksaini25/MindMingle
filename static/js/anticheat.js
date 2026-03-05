/**
 * MindMingle — Anti-Cheat
 */
(function () {
    'use strict';
    const attemptId = document.body.dataset.attemptId;
    if (!attemptId) return;

    const quizArea = document.getElementById('quiz-area');
    if (quizArea) {
        ['copy', 'paste', 'cut'].forEach(evt => {
            quizArea.addEventListener(evt, e => { e.preventDefault(); showWarn('Action disabled during quiz.'); });
        });
        quizArea.addEventListener('contextmenu', e => { e.preventDefault(); });
    }

    let losses = 0;
    document.addEventListener('visibilitychange', () => {
        if (document.hidden) { losses++; reportLoss(); showWarn(`Tab switch detected! (${losses}x)`); }
    });
    window.addEventListener('blur', () => { losses++; reportLoss(); });

    function reportLoss() {
        const csrf = document.querySelector('[name=csrfmiddlewaretoken]')?.value || '';
        fetch(`/attempts/${attemptId}/focus-loss/`, {
            method: 'POST', headers: { 'X-CSRFToken': csrf, 'Content-Type': 'application/x-www-form-urlencoded' }
        }).catch(() => { });
    }

    function showWarn(msg) {
        const old = document.getElementById('anticheat-warning');
        if (old) old.remove();
        const el = document.createElement('div');
        el.id = 'anticheat-warning';
        el.style.cssText = 'position:fixed;top:60px;left:50%;transform:translateX(-50%);background:#fef3c7;color:#92400e;padding:12px 24px;border-radius:10px;font-size:.88rem;font-weight:500;z-index:1000;box-shadow:0 4px 12px rgba(0,0,0,.15);border:1px solid #fde68a;';
        el.textContent = msg;
        document.body.appendChild(el);
        setTimeout(() => { el.style.opacity = '0'; el.style.transition = 'opacity .3s'; setTimeout(() => el.remove(), 300); }, 3000);
    }
})();

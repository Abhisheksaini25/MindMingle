/**
 * MindMingle — Chart.js Analytics
 */
function initCharts() {
    loadAccuracyChart();
    loadSectionChart();
    loadDistributionChart();
    loadTimeChart();
}

function loadAccuracyChart() {
    fetch('/analytics/chart/accuracy/')
        .then(r => r.json())
        .then(data => {
            const ctx = document.getElementById('accuracyChart');
            if (!ctx) return;
            new Chart(ctx, {
                type: 'line',
                data: {
                    labels: data.labels,
                    datasets: [{
                        label: 'Accuracy %',
                        data: data.data,
                        borderColor: '#6366f1',
                        backgroundColor: 'rgba(99,102,241,0.1)',
                        fill: true, tension: 0.4,
                        pointBackgroundColor: '#6366f1',
                        pointBorderWidth: 2, pointRadius: 4,
                    }]
                },
                options: chartOptions('Accuracy Over Time', '%')
            });
        });
}

function loadSectionChart() {
    fetch('/analytics/chart/sections/')
        .then(r => r.json())
        .then(data => {
            const ctx = document.getElementById('sectionChart');
            if (!ctx) return;
            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: data.labels,
                    datasets: [{
                        label: 'Avg Score %',
                        data: data.data,
                        backgroundColor: createGradientArray(data.data.length),
                        borderRadius: 8, borderSkipped: false,
                    }]
                },
                options: chartOptions('Section Performance', '%')
            });
        });
}

function loadDistributionChart() {
    fetch('/analytics/chart/distribution/')
        .then(r => r.json())
        .then(data => {
            const ctx = document.getElementById('distributionChart');
            if (!ctx) return;
            new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: data.labels,
                    datasets: [{
                        data: data.data,
                        backgroundColor: ['#10b981', '#ef4444', '#94a3b8'],
                        borderWidth: 0, spacing: 2,
                    }]
                },
                options: {
                    responsive: true, maintainAspectRatio: false,
                    plugins: {
                        legend: { position: 'bottom', labels: { padding: 16, usePointStyle: true } },
                        title: { display: true, text: 'Answer Distribution', font: { size: 14, weight: '600' }, padding: { bottom: 16 } }
                    },
                    cutout: '65%',
                }
            });
        });
}

function loadTimeChart() {
    fetch('/analytics/chart/time/')
        .then(r => r.json())
        .then(data => {
            const ctx = document.getElementById('timeChart');
            if (!ctx) return;
            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: data.labels,
                    datasets: [{
                        label: 'Time (min)',
                        data: data.data,
                        backgroundColor: 'rgba(6,182,212,0.7)',
                        borderRadius: 8,
                    }]
                },
                options: chartOptions('Time per Quiz', 'min')
            });
        });
}

function chartOptions(title, unit) {
    return {
        responsive: true, maintainAspectRatio: false,
        plugins: {
            legend: { display: false },
            title: { display: true, text: title, font: { size: 14, weight: '600' }, padding: { bottom: 16 } }
        },
        scales: {
            y: { beginAtZero: true, ticks: { callback: v => v + unit }, grid: { color: 'rgba(0,0,0,0.05)' } },
            x: { grid: { display: false } }
        }
    };
}

function createGradientArray(count) {
    const colors = ['#6366f1', '#818cf8', '#a5b4fc', '#06b6d4', '#22d3ee', '#10b981', '#34d399', '#f59e0b', '#fbbf24', '#ef4444'];
    return Array.from({ length: count }, (_, i) => colors[i % colors.length]);
}

document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('accuracyChart')) initCharts();
});

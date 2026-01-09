/**
 * Simulation Chart - Dynamic Visualization for Resource Planning Analysis
 *
 * This module provides interactive ECharts visualization for Monte Carlo
 * simulation results showing how team size affects project delivery time.
 */

// Chart instance reference
let simulationChart = null;
let simulationStatsData = null;
let currentExecution = null;

/**
 * Load simulation statistics from the API and render the chart
 * @param {string} execution - The execution path identifier
 */
function loadSimulationChart(execution) {
    const container = document.getElementById('simulation-chart-container');
    if (!container) return;

    currentExecution = execution;

    fetch(`/api/chart/simulation-stats/${execution}`)
        .then(response => response.json())
        .then(data => {
            if (data.error || !data.slot_stats || data.slot_stats.length === 0) {
                container.innerHTML = `
                    <div class="flex items-center justify-center h-full text-ink-400">
                        <div class="text-center">
                            <p class="text-sm">${data.error || 'No simulation data available'}</p>
                        </div>
                    </div>`;
                return;
            }
            simulationStatsData = data;
            renderSimulationChart(data.slot_stats, container);
            renderStatsSummary(data);
            renderDeltaTable(data.slot_stats);
            renderAnnotationToggle();
        })
        .catch(error => {
            console.error('Simulation chart error:', error);
            container.innerHTML = '<div class="flex items-center justify-center h-full text-negative">Error loading simulation data</div>';
        });
}

/**
 * Calculate deltas between consecutive data points
 * @param {Array} stats - Array of slot statistics
 * @returns {Array} Array of delta objects
 */
function calculateDeltas(stats) {
    const deltas = [];
    for (let i = 1; i < stats.length; i++) {
        const prev = stats[i - 1];
        const curr = stats[i];

        const meanDelta = prev.mean_duration - curr.mean_duration;
        const meanPct = (meanDelta / prev.mean_duration) * 100;
        const p85Delta = prev.p85_duration - curr.p85_duration;
        const p85Pct = (p85Delta / prev.p85_duration) * 100;

        deltas.push({
            fromSlot: prev.slot,
            toSlot: curr.slot,
            meanDelta: Math.round(meanDelta),
            meanPct: meanPct.toFixed(1),
            p85Delta: Math.round(p85Delta),
            p85Pct: p85Pct.toFixed(1),
            // Midpoint values for annotation positioning
            meanMidpoint: (prev.mean_duration + curr.mean_duration) / 2,
            p85Midpoint: (prev.p85_duration + curr.p85_duration) / 2
        });
    }
    return deltas;
}

// Track which series to show delta annotations for
let showDeltaAnnotations = 'mean'; // 'mean', 'p85', or 'none'

/**
 * Render the ECharts visualization with simulation data
 * @param {Array} stats - Array of slot statistics
 * @param {HTMLElement} container - The container element for the chart
 */
function renderSimulationChart(stats, container) {
    // Wait for ECharts to be ready
    if (typeof echarts === 'undefined') {
        setTimeout(() => renderSimulationChart(stats, container), 50);
        return;
    }

    // Clear container and initialize chart
    container.innerHTML = '';
    simulationChart = echarts.init(container);

    const slots = stats.map(s => s.slot + ' devs');
    const meanData = stats.map(s => s.mean_duration);
    const p85Data = stats.map(s => s.p85_duration);
    const ciLower = stats.map(s => s.ci_95_lower);
    const ciUpper = stats.map(s => s.ci_95_upper);

    // Calculate deltas for annotations and tooltip
    const deltas = calculateDeltas(stats);

    const option = {
        tooltip: {
            trigger: 'axis',
            backgroundColor: 'rgba(255, 255, 255, 0.98)',
            borderColor: '#e5e7eb',
            borderWidth: 1,
            textStyle: { color: '#374151' },
            formatter: function(params) {
                const slotIdx = params[0].dataIndex;
                const stat = stats[slotIdx];

                // Find delta info (improvement from previous slot)
                let deltaHtml = '';
                if (slotIdx > 0) {
                    const delta = deltas[slotIdx - 1];
                    deltaHtml = `
                        <div class="mt-2 pt-2 border-t border-ink-200">
                            <div class="text-xs text-ink-400 mb-1">Improvement from ${delta.fromSlot} \u2192 ${delta.toSlot} devs:</div>
                            <div class="flex justify-between gap-4">
                                <span class="text-ink-500">Mean:</span>
                                <span class="font-mono text-green-600">\u2212${delta.meanDelta}d (\u2212${delta.meanPct}%)</span>
                            </div>
                            <div class="flex justify-between gap-4">
                                <span class="text-ink-500">P85:</span>
                                <span class="font-mono text-green-600">\u2212${delta.p85Delta}d (\u2212${delta.p85Pct}%)</span>
                            </div>
                        </div>
                    `;
                }

                return `
                    <div class="p-1">
                        <div class="font-medium text-ink-800 mb-2">${stat.slot} Developers</div>
                        <div class="space-y-1 text-sm">
                            <div class="flex justify-between gap-4">
                                <span class="text-ink-500">Mean:</span>
                                <span class="font-mono font-medium">${Math.round(stat.mean_duration)} days</span>
                            </div>
                            <div class="flex justify-between gap-4">
                                <span class="text-ink-500">P85 (85% confidence):</span>
                                <span class="font-mono font-medium text-amber-600">${Math.round(stat.p85_duration)} days</span>
                            </div>
                            <div class="flex justify-between gap-4">
                                <span class="text-ink-500">95% CI:</span>
                                <span class="font-mono">${Math.round(stat.ci_95_lower)} - ${Math.round(stat.ci_95_upper)} days</span>
                            </div>
                            <div class="flex justify-between gap-4">
                                <span class="text-ink-500">Std Dev:</span>
                                <span class="font-mono">\u00b1${Math.round(stat.std_deviation)} days</span>
                            </div>
                            <div class="flex justify-between gap-4 pt-1 border-t border-ink-100">
                                <span class="text-ink-500">Success Rate:</span>
                                <span class="font-mono">${Math.round(stat.success_rate)}%</span>
                            </div>
                        </div>
                        ${deltaHtml}
                    </div>
                `;
            }
        },
        legend: {
            data: ['Mean Duration', 'P85 (Planning)', '95% Confidence'],
            bottom: 0,
            textStyle: { color: '#6b7280' }
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '15%',
            top: '12%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            data: slots,
            name: 'Team Size',
            nameLocation: 'middle',
            nameGap: 30,
            nameTextStyle: { color: '#6b7280', fontWeight: 500 },
            axisLine: { lineStyle: { color: '#e5e7eb' } },
            axisTick: { lineStyle: { color: '#e5e7eb' } },
            axisLabel: { color: '#374151' }
        },
        yAxis: {
            type: 'value',
            name: 'Project Duration (days)',
            nameTextStyle: { color: '#6b7280', fontWeight: 500 },
            axisLine: { lineStyle: { color: '#e5e7eb' } },
            axisTick: { lineStyle: { color: '#e5e7eb' } },
            axisLabel: { color: '#374151' },
            splitLine: { lineStyle: { color: '#f3f4f6', type: 'dashed' } }
        },
        series: [
            // Confidence interval band (area between CI lower and upper)
            {
                name: '95% Confidence',
                type: 'line',
                data: ciUpper,
                lineStyle: { opacity: 0 },
                areaStyle: {
                    color: 'rgba(59, 130, 246, 0.1)'
                },
                stack: 'confidence-upper',
                symbol: 'none',
                z: 1
            },
            {
                name: 'CI-Lower',
                type: 'line',
                data: ciLower,
                lineStyle: { opacity: 0 },
                areaStyle: {
                    color: 'rgba(255, 255, 255, 1)'
                },
                stack: 'confidence-lower',
                symbol: 'none',
                z: 2,
                tooltip: { show: false }
            },
            // Mean line - circle size represents reduction % from previous point
            {
                name: 'Mean Duration',
                type: 'line',
                data: meanData,
                smooth: true,
                symbol: 'circle',
                symbolSize: function(value, params) {
                    if (showDeltaAnnotations === 'none') return 8;
                    const idx = params.dataIndex;
                    if (idx === 0) return 8;  // First point: no delta
                    const delta = deltas[idx - 1];
                    const pct = showDeltaAnnotations === 'mean'
                        ? parseFloat(delta.meanPct)
                        : parseFloat(delta.p85Pct);
                    // Scale: 10% -> 12px, 20% -> 16px, 30% -> 20px (max 24px)
                    return Math.max(10, Math.min(24, 6 + pct * 0.6));
                },
                lineStyle: {
                    color: '#3b82f6',
                    width: 3
                },
                itemStyle: {
                    color: '#3b82f6',
                    borderColor: '#fff',
                    borderWidth: 2
                },
                label: {
                    show: true,
                    position: 'top',
                    distance: 14,
                    formatter: function(params) {
                        return Math.round(params.value);
                    },
                    color: '#3b82f6',
                    fontWeight: 'bold',
                    fontSize: 11
                },
                z: 10
            },
            // P85 line - circle size represents reduction % from previous point
            {
                name: 'P85 (Planning)',
                type: 'line',
                data: p85Data,
                smooth: true,
                symbol: 'circle',
                symbolSize: function(value, params) {
                    if (showDeltaAnnotations === 'none') return 8;
                    const idx = params.dataIndex;
                    if (idx === 0) return 8;  // First point: no delta
                    const delta = deltas[idx - 1];
                    const pct = showDeltaAnnotations === 'mean'
                        ? parseFloat(delta.meanPct)
                        : parseFloat(delta.p85Pct);
                    // Scale: 10% -> 12px, 20% -> 16px, 30% -> 20px (max 24px)
                    return Math.max(10, Math.min(24, 6 + pct * 0.6));
                },
                lineStyle: {
                    color: '#f59e0b',
                    width: 2,
                    type: 'dashed'
                },
                itemStyle: {
                    color: '#f59e0b',
                    borderColor: '#fff',
                    borderWidth: 2
                },
                label: {
                    show: true,
                    position: 'bottom',
                    distance: 14,
                    formatter: function(params) {
                        return Math.round(params.value);
                    },
                    color: '#f59e0b',
                    fontWeight: 'bold',
                    fontSize: 11
                },
                z: 9
            }
        ].filter(Boolean)  // Remove null entries
    };

    // Clear previous option and set new one (needed for annotation toggle)
    simulationChart.setOption(option, { notMerge: true });

    // Handle resize
    window.addEventListener('resize', () => {
        if (simulationChart) simulationChart.resize();
    });
}

/**
 * Render the statistics summary cards and business interpretation
 * @param {Object} data - The full simulation data including slot_stats and aggregate
 */
function renderStatsSummary(data) {
    const { slot_stats } = data;
    const cardsContainer = document.getElementById('stats-summary-cards');
    const interpretationContainer = document.getElementById('stats-interpretation');
    const runCountEl = document.getElementById('simulation-run-count');

    if (!cardsContainer || !interpretationContainer) return;

    // Update run count
    const totalRuns = slot_stats.reduce((sum, s) => sum + s.simulation_runs, 0);
    if (runCountEl) {
        runCountEl.textContent = `Based on ${totalRuns.toLocaleString()} Monte Carlo simulations`;
    }

    // Find optimal slot (best balance of speed and team size)
    const optimalSlot = findOptimalSlot(slot_stats);
    const fastestSlot = slot_stats.reduce((a, b) => a.mean_duration < b.mean_duration ? a : b);
    const slowestSlot = slot_stats.reduce((a, b) => a.mean_duration > b.mean_duration ? a : b);

    // Calculate time savings
    const timeSavings = slowestSlot.mean_duration - fastestSlot.mean_duration;
    const timeSavingsPct = ((timeSavings / slowestSlot.mean_duration) * 100).toFixed(0);

    // Render summary cards (all day values as integers) with business explanations
    cardsContainer.innerHTML = `
        <div class="bg-white border border-ink-200 p-3 rounded-lg">
            <div class="flex items-center gap-2 mb-1">
                <div class="w-2 h-2 rounded-full bg-green-500"></div>
                <span class="text-xs text-ink-500 uppercase tracking-wider">Fastest Delivery</span>
            </div>
            <p class="text-xl font-light text-ink-900">${Math.round(fastestSlot.mean_duration)} <span class="text-sm text-ink-400">days</span></p>
            <p class="text-xs text-ink-500 mt-1">with ${fastestSlot.slot} developers</p>
            <p class="text-xs text-ink-400 mt-2 border-t border-ink-100 pt-2">
                The shortest possible timeline if you assign the maximum team size (${fastestSlot.slot} people) to this project.
            </p>
        </div>
        <div class="bg-white border border-ink-200 p-3 rounded-lg">
            <div class="flex items-center gap-2 mb-1">
                <div class="w-2 h-2 rounded-full bg-amber-500"></div>
                <span class="text-xs text-ink-500 uppercase tracking-wider">Conservative Est.</span>
            </div>
            <p class="text-xl font-light text-ink-900">${Math.round(optimalSlot.p85_duration)} <span class="text-sm text-ink-400">days</span></p>
            <p class="text-xs text-ink-500 mt-1">P85 with ${optimalSlot.slot} devs (85% confidence)</p>
            <p class="text-xs text-ink-400 mt-2 border-t border-ink-100 pt-2">
                Use this for client commitments. 85% of simulations finished within this time, giving you a safety buffer.
            </p>
        </div>
        <div class="bg-white border border-ink-200 p-3 rounded-lg">
            <div class="flex items-center gap-2 mb-1">
                <div class="w-2 h-2 rounded-full bg-blue-500"></div>
                <span class="text-xs text-ink-500 uppercase tracking-wider">Time Savings</span>
            </div>
            <p class="text-xl font-light text-ink-900">${Math.round(timeSavings)} <span class="text-sm text-ink-400">days</span></p>
            <p class="text-xs text-ink-500 mt-1">${timeSavingsPct}% faster with optimal team</p>
            <p class="text-xs text-ink-400 mt-2 border-t border-ink-100 pt-2">
                How much time you save by using ${fastestSlot.slot} developers instead of ${slowestSlot.slot}. Consider this when evaluating team scaling costs vs. time-to-market.
            </p>
        </div>
        <div class="bg-white border border-ink-200 p-3 rounded-lg">
            <div class="flex items-center gap-2 mb-1">
                <div class="w-2 h-2 rounded-full bg-purple-500"></div>
                <span class="text-xs text-ink-500 uppercase tracking-wider">Avg Success Rate</span>
            </div>
            <p class="text-xl font-light text-ink-900">${Math.round(slot_stats.reduce((s, x) => s + x.success_rate, 0) / slot_stats.length)}<span class="text-sm text-ink-400">%</span></p>
            <p class="text-xs text-ink-500 mt-1">across all configurations</p>
            <p class="text-xs text-ink-400 mt-2 border-t border-ink-100 pt-2">
                Percentage of simulations that completed successfully without exceeding iteration limits. Higher is better.
            </p>
        </div>
    `;

    // Render business interpretation
    const diminishingReturnsPoint = findDiminishingReturnsPoint(slot_stats);

    interpretationContainer.innerHTML = `
        <div class="space-y-3">
            <div class="flex items-start gap-3">
                <div class="w-6 h-6 rounded-full bg-blue-100 flex items-center justify-center flex-shrink-0 mt-0.5">
                    <svg class="w-3.5 h-3.5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
                    </svg>
                </div>
                <div>
                    <h5 class="text-sm font-medium text-ink-800">What This Means for Planning</h5>
                    <p class="text-sm text-ink-600 mt-1">
                        Based on ${totalRuns.toLocaleString()} Monte Carlo simulations, we project that with
                        <strong>${optimalSlot.slot} developers</strong>, the project will complete in
                        <strong>${Math.round(optimalSlot.mean_duration)} days on average</strong>.
                        For risk-adjusted planning, use the P85 estimate of <strong>${Math.round(optimalSlot.p85_duration)} days</strong>
                        (85% of simulations completed within this time).
                    </p>
                </div>
            </div>
            <div class="flex items-start gap-3">
                <div class="w-6 h-6 rounded-full bg-amber-100 flex items-center justify-center flex-shrink-0 mt-0.5">
                    <svg class="w-3.5 h-3.5 text-amber-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
                    </svg>
                </div>
                <div>
                    <h5 class="text-sm font-medium text-ink-800">Diminishing Returns</h5>
                    <p class="text-sm text-ink-600 mt-1">
                        ${diminishingReturnsPoint ?
                            `Adding more than <strong>${diminishingReturnsPoint.slot} developers</strong> shows diminishing returns.
                            The marginal time savings drops significantly beyond this point, making additional team members less cost-effective.` :
                            'The data shows consistent benefits from adding team members across all configurations tested.'}
                    </p>
                </div>
            </div>
            <div class="flex items-start gap-3">
                <div class="w-6 h-6 rounded-full bg-green-100 flex items-center justify-center flex-shrink-0 mt-0.5">
                    <svg class="w-3.5 h-3.5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
                    </svg>
                </div>
                <div>
                    <h5 class="text-sm font-medium text-ink-800">Confidence Interval Explained</h5>
                    <p class="text-sm text-ink-600 mt-1">
                        The 95% confidence interval means we can be 95% certain the actual duration will fall within the shaded range.
                        For ${optimalSlot.slot} developers, this is <strong>${Math.round(optimalSlot.ci_95_lower)} to ${Math.round(optimalSlot.ci_95_upper)} days</strong>.
                        The standard deviation of \u00b1${Math.round(optimalSlot.std_deviation)} days indicates the typical variation from the mean.
                    </p>
                </div>
            </div>
        </div>
    `;
}

/**
 * Find the optimal slot based on efficiency metrics
 * @param {Array} stats - Array of slot statistics
 * @returns {Object} The optimal slot statistics
 */
function findOptimalSlot(stats) {
    // Find the slot with best efficiency (middle point is often optimal)
    const midIndex = Math.floor(stats.length / 2);
    return stats[midIndex] || stats[0];
}

/**
 * Find the point where adding more developers shows diminishing returns
 * @param {Array} stats - Array of slot statistics
 * @returns {Object|null} The slot before diminishing returns, or null if consistent
 */
function findDiminishingReturnsPoint(stats) {
    // Find where adding more devs gives less than 10% improvement
    for (let i = 1; i < stats.length; i++) {
        const prev = stats[i - 1];
        const curr = stats[i];
        const improvement = (prev.mean_duration - curr.mean_duration) / prev.mean_duration * 100;
        if (improvement < 10) {
            return prev;
        }
    }
    return null;
}

/**
 * Render the annotation toggle buttons
 */
function renderAnnotationToggle() {
    const toggleContainer = document.getElementById('annotation-toggle');
    if (!toggleContainer) return;

    const buttons = ['mean', 'p85', 'none'];
    const labels = { mean: 'Mean', p85: 'P85', none: 'None' };

    toggleContainer.innerHTML = buttons.map(btn => `
        <button onclick="setDeltaAnnotation('${btn}')"
                class="px-2 py-1 text-xs ${showDeltaAnnotations === btn
                    ? 'bg-ink-700 text-white'
                    : 'bg-white text-ink-600 border border-ink-200 hover:bg-ink-50'}"
                data-annotation="${btn}">
            ${labels[btn]}
        </button>
    `).join('');
}

/**
 * Set delta annotation mode and re-render chart
 * @param {string} mode - 'mean', 'p85', or 'none'
 */
function setDeltaAnnotation(mode) {
    showDeltaAnnotations = mode;
    renderAnnotationToggle();
    if (simulationStatsData) {
        const container = document.getElementById('simulation-chart-container');
        renderSimulationChart(simulationStatsData.slot_stats, container);
    }
}

/**
 * Render the delta table showing improvements between team sizes
 * @param {Array} stats - Array of slot statistics
 */
function renderDeltaTable(stats) {
    const tableContainer = document.getElementById('delta-table');
    if (!tableContainer || stats.length < 2) {
        if (tableContainer) tableContainer.innerHTML = '';
        return;
    }

    const deltas = calculateDeltas(stats);

    let html = `
        <div class="overflow-x-auto">
            <table class="w-full text-sm">
                <thead>
                    <tr class="border-b border-ink-200">
                        <th class="py-2 px-3 text-left text-xs font-medium text-ink-500 uppercase">Transition</th>
                        <th class="py-2 px-3 text-right text-xs font-medium text-ink-500 uppercase">Mean \u0394</th>
                        <th class="py-2 px-3 text-right text-xs font-medium text-ink-500 uppercase">Mean %</th>
                        <th class="py-2 px-3 text-right text-xs font-medium text-ink-500 uppercase">P85 \u0394</th>
                        <th class="py-2 px-3 text-right text-xs font-medium text-ink-500 uppercase">P85 %</th>
                    </tr>
                </thead>
                <tbody>
    `;

    deltas.forEach((d, idx) => {
        html += `
            <tr class="${idx % 2 === 0 ? 'bg-white' : 'bg-ink-50'}">
                <td class="py-2 px-3 font-mono text-ink-700">${d.fromSlot} \u2192 ${d.toSlot} devs</td>
                <td class="py-2 px-3 text-right font-mono text-green-600">\u2212${d.meanDelta}d</td>
                <td class="py-2 px-3 text-right font-mono text-green-600">\u2212${d.meanPct}%</td>
                <td class="py-2 px-3 text-right font-mono text-amber-600">\u2212${d.p85Delta}d</td>
                <td class="py-2 px-3 text-right font-mono text-amber-600">\u2212${d.p85Pct}%</td>
            </tr>
        `;
    });

    // Add summary row
    const totalMeanReduction = stats[0].mean_duration - stats[stats.length - 1].mean_duration;
    const totalMeanPct = ((totalMeanReduction / stats[0].mean_duration) * 100).toFixed(1);
    const totalP85Reduction = stats[0].p85_duration - stats[stats.length - 1].p85_duration;
    const totalP85Pct = ((totalP85Reduction / stats[0].p85_duration) * 100).toFixed(1);

    html += `
                </tbody>
                <tfoot>
                    <tr class="border-t-2 border-ink-300 bg-ink-100">
                        <td class="py-2 px-3 font-medium text-ink-700">Total (${stats[0].slot} \u2192 ${stats[stats.length - 1].slot})</td>
                        <td class="py-2 px-3 text-right font-mono font-bold text-green-700">\u2212${Math.round(totalMeanReduction)}d</td>
                        <td class="py-2 px-3 text-right font-mono font-bold text-green-700">\u2212${totalMeanPct}%</td>
                        <td class="py-2 px-3 text-right font-mono font-bold text-amber-700">\u2212${Math.round(totalP85Reduction)}d</td>
                        <td class="py-2 px-3 text-right font-mono font-bold text-amber-700">\u2212${totalP85Pct}%</td>
                    </tr>
                </tfoot>
            </table>
        </div>
    `;

    tableContainer.innerHTML = html;
}

/**
 * Refresh the simulation chart (re-fetch and re-render)
 * @param {string} execution - The execution path identifier
 */
function refreshSimulationChart(execution) {
    loadSimulationChart(execution || currentExecution);
}

// Export for use in templates
window.loadSimulationChart = loadSimulationChart;
window.refreshSimulationChart = refreshSimulationChart;
window.setDeltaAnnotation = setDeltaAnnotation;

/**
 * Profitability Charts Module
 *
 * Provides interactive ECharts visualizations for profitability decisions:
 * - Break-Even Analysis with Loss Zone
 * - Profitability KPI Cards
 *
 * Answers the key question: "What discount is safe for this project?"
 */

// Module state
let profitabilityData = null;
let profitBreakEvenChart = null;
let profitSelectedSlot = null;
let profitSelectedDiscount = null;
let profitCurrentExecution = null;

/**
 * Load profitability matrix data and render visualizations.
 * @param {string} execution - Execution path
 * @param {string|null} initialSlot - Optional initial slot selection
 * @param {number|null} initialDiscount - Optional initial discount selection
 */
function loadProfitabilityCharts(execution, initialSlot = null, initialDiscount = null) {
    profitCurrentExecution = execution;
    profitSelectedSlot = initialSlot;
    profitSelectedDiscount = initialDiscount;

    const url = `/api/chart/profitability-matrix/${execution}`;
    console.log('Fetching profitability data from:', url);

    fetch(url)
        .then(response => {
            console.log('Profitability API response status:', response.status);
            return response.json();
        })
        .then(data => {
            console.log('Profitability API data:', data);
            if (data.error) {
                showProfitabilityError(data.error);
                return;
            }
            profitabilityData = data;
            renderAllProfitabilityCharts(data);
        })
        .catch(error => {
            console.error('Profitability fetch error:', error);
            showProfitabilityError('Failed to load profitability data');
        });
}

/**
 * Show error message in chart containers.
 * @param {string} message - Error message
 */
function showProfitabilityError(message) {
    const containers = [
        'break-even-chart',
        'profitability-kpi-cards'
    ];

    containers.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.innerHTML = `<div class="flex items-center justify-center h-full text-ink-400">${message}</div>`;
        }
    });
}

/**
 * Render all profitability charts.
 * @param {object} data - API response data
 */
function renderAllProfitabilityCharts(data) {
    renderProfitabilityKPIs(data);

    // Render break-even for first slot or selected slot
    const slots = Object.keys(data.break_even_curves);
    const targetSlot = profitSelectedSlot || (slots.length > 0 ? String(Math.min(...slots.map(Number))) : null);
    if (targetSlot) {
        renderBreakEvenChart(data.break_even_curves, targetSlot);
    }
}

/**
 * Render profitability KPI cards.
 * @param {object} data - Full API data
 */
function renderProfitabilityKPIs(data) {
    const container = document.getElementById('profitability-kpi-cards');
    if (!container) return;

    const summary = data.summary || {};
    const maxSafeDiscount = summary.universal_max_safe_discount || 0;

    // Get current selection data
    let profitProb = 100;
    let marginP85 = 0;
    let breakEvenRate = 0;

    if (profitSelectedSlot && profitSelectedDiscount !== null && data.heatmap?.data) {
        const match = data.heatmap.data.find(d =>
            d.slot === profitSelectedSlot && d.discount === profitSelectedDiscount
        );
        if (match) {
            profitProb = Math.round(match.profit_prob * 100);
            marginP85 = match.margin_p85;
        }
    } else if (data.heatmap?.data?.length > 0) {
        // Use first cell as default
        const first = data.heatmap.data[0];
        profitProb = Math.round(first.profit_prob * 100);
        marginP85 = first.margin_p85;
    }

    // Get break-even rate from curves
    if (data.break_even_curves) {
        const slots = Object.keys(data.break_even_curves);
        const targetSlot = profitSelectedSlot || (slots.length > 0 ? String(Math.min(...slots.map(Number))) : null);
        if (targetSlot && data.break_even_curves[targetSlot]) {
            breakEvenRate = data.break_even_curves[targetSlot].break_even_rate || 0;
        }
    }

    // Format values
    const marginColor = marginP85 >= 0 ? 'text-green-600' : 'text-red-600';
    const marginSign = marginP85 >= 0 ? '+' : '';
    const probColor = profitProb >= 85 ? 'text-green-600' : profitProb >= 50 ? 'text-amber-600' : 'text-red-600';

    container.innerHTML = `
        <div class="bg-white border border-ink-200 p-4 relative group/safedisc">
            <div class="flex items-center gap-2 mb-2">
                <div class="w-2 h-2 rounded-full bg-green-500"></div>
                <span class="text-xs text-ink-500 uppercase tracking-wider">Max Safe Discount</span>
                <svg class="w-3 h-3 text-ink-300 cursor-help" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
            </div>
            <p class="text-2xl font-light text-green-600">${maxSafeDiscount}%</p>
            <p class="text-xs text-ink-400 mt-2 border-t border-ink-100 pt-2">85%+ profit probability</p>
            <div class="absolute left-1/2 -translate-x-1/2 bottom-full mb-2 w-52 p-2 bg-ink-800 text-white text-xs rounded shadow-lg invisible opacity-0 group-hover/safedisc:visible group-hover/safedisc:opacity-100 transition-all duration-200 z-50">
                Highest discount that maintains 85%+ profit probability across all team configurations.
                <div class="absolute left-1/2 -translate-x-1/2 top-full w-0 h-0 border-l-4 border-r-4 border-t-4 border-transparent border-t-ink-800"></div>
            </div>
        </div>
        <div class="bg-white border border-ink-200 p-4 relative group/profprob">
            <div class="flex items-center gap-2 mb-2">
                <div class="w-2 h-2 rounded-full ${profitProb >= 85 ? 'bg-green-500' : profitProb >= 50 ? 'bg-amber-500' : 'bg-red-500'}"></div>
                <span class="text-xs text-ink-500 uppercase tracking-wider">Profit Probability</span>
                <svg class="w-3 h-3 text-ink-300 cursor-help" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
            </div>
            <p class="text-2xl font-light ${probColor}">${profitProb}%</p>
            <p class="text-xs text-ink-400 mt-2 border-t border-ink-100 pt-2">At current selection</p>
            <div class="absolute left-1/2 -translate-x-1/2 bottom-full mb-2 w-52 p-2 bg-ink-800 text-white text-xs rounded shadow-lg invisible opacity-0 group-hover/profprob:visible group-hover/profprob:opacity-100 transition-all duration-200 z-50">
                Monte Carlo probability of profit at current team size and discount. Above 85% is safe for planning.
                <div class="absolute left-1/2 -translate-x-1/2 top-full w-0 h-0 border-l-4 border-r-4 border-t-4 border-transparent border-t-ink-800"></div>
            </div>
        </div>
        <div class="bg-white border border-ink-200 p-4 relative group/breakeven">
            <div class="flex items-center gap-2 mb-2">
                <div class="w-2 h-2 rounded-full bg-ink-400"></div>
                <span class="text-xs text-ink-500 uppercase tracking-wider">Break-Even Rate</span>
                <svg class="w-3 h-3 text-ink-300 cursor-help" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
            </div>
            <p class="text-2xl font-light text-ink-700">$${breakEvenRate.toFixed(0)}/hr</p>
            <p class="text-xs text-ink-400 mt-2 border-t border-ink-100 pt-2">Minimum viable rate</p>
            <div class="absolute left-1/2 -translate-x-1/2 bottom-full mb-2 w-52 p-2 bg-ink-800 text-white text-xs rounded shadow-lg invisible opacity-0 group-hover/breakeven:visible group-hover/breakeven:opacity-100 transition-all duration-200 z-50">
                Minimum hourly rate to cover all project costs. Charging below this rate guarantees a loss.
                <div class="absolute left-1/2 -translate-x-1/2 top-full w-0 h-0 border-l-4 border-r-4 border-t-4 border-transparent border-t-ink-800"></div>
            </div>
        </div>
        <div class="bg-white border border-ink-200 p-4 relative group/margin">
            <div class="flex items-center gap-2 mb-2">
                <div class="w-2 h-2 rounded-full ${marginP85 >= 0 ? 'bg-green-500' : 'bg-red-500'}"></div>
                <span class="text-xs text-ink-500 uppercase tracking-wider">Margin P85</span>
                <svg class="w-3 h-3 text-ink-300 cursor-help" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
            </div>
            <p class="text-2xl font-light ${marginColor}">${marginSign}$${Math.abs(marginP85).toLocaleString()}</p>
            <p class="text-xs text-ink-400 mt-2 border-t border-ink-100 pt-2">${marginP85 >= 0 ? 'Expected profit' : 'Expected loss'}</p>
            <div class="absolute left-1/2 -translate-x-1/2 bottom-full mb-2 w-52 p-2 bg-ink-800 text-white text-xs rounded shadow-lg invisible opacity-0 group-hover/margin:visible group-hover/margin:opacity-100 transition-all duration-200 z-50">
                Expected profit/loss at 85% confidence level. Negative values indicate loss risk at current pricing.
                <div class="absolute left-1/2 -translate-x-1/2 top-full w-0 h-0 border-l-4 border-r-4 border-t-4 border-transparent border-t-ink-800"></div>
            </div>
        </div>
    `;
}

/**
 * Render Break-Even Analysis Chart with Loss Zone.
 * @param {object} breakEvenData - Break-even curves data
 * @param {string} slot - Selected slot
 */
function renderBreakEvenChart(breakEvenData, slot) {
    const container = document.getElementById('break-even-chart');
    if (!container || typeof echarts === 'undefined') {
        console.error('Break-even container or ECharts not available');
        return;
    }

    // Dispose existing chart
    if (profitBreakEvenChart) {
        profitBreakEvenChart.dispose();
    }

    const slotData = breakEvenData[slot];
    if (!slotData) {
        container.innerHTML = '<div class="flex items-center justify-center h-full text-ink-400">No data for this slot</div>';
        return;
    }

    profitBreakEvenChart = echarts.init(container);

    // Convert probabilities to percentages
    const probsPercent = slotData.probabilities.map(p => Math.round(p * 100));
    const discountLabels = slotData.discounts.map(d => d + '%');

    const option = {
        tooltip: {
            trigger: 'axis',
            formatter: function(params) {
                const idx = params[0].dataIndex;
                const discount = slotData.discounts[idx];
                const prob = probsPercent[idx];
                const status = prob >= 85 ? 'Safe' : prob >= 50 ? 'Risky' : 'Loss Zone';
                const color = prob >= 85 ? '#22c55e' : prob >= 50 ? '#f59e0b' : '#ef4444';
                return `
                    <div style="padding: 8px;">
                        <div style="font-weight: 500;">Discount: ${discount}%</div>
                        <div>Profit Probability: <strong style="color: ${color}">${prob}%</strong></div>
                        <div style="color: ${color}">${status}</div>
                    </div>
                `;
            }
        },
        grid: {
            left: '12%',
            right: '5%',
            top: '15%',
            bottom: '15%'
        },
        xAxis: {
            type: 'category',
            data: discountLabels,
            name: 'Discount',
            nameLocation: 'middle',
            nameGap: 30,
            nameTextStyle: { fontSize: 12, color: '#525252' },
            axisLabel: { fontSize: 11, color: '#525252' }
        },
        yAxis: {
            type: 'value',
            name: 'Profit Probability',
            nameLocation: 'middle',
            nameGap: 45,
            nameTextStyle: { fontSize: 12, color: '#525252' },
            max: 100,
            min: 0,
            axisLabel: {
                formatter: '{value}%',
                fontSize: 11,
                color: '#525252'
            },
            splitLine: { lineStyle: { color: '#e5e5e5' } }
        },
        series: [
            {
                name: 'Profit Probability',
                type: 'line',
                data: probsPercent,
                smooth: true,
                symbol: 'circle',
                symbolSize: 8,
                lineStyle: {
                    width: 3,
                    color: '#3b82f6'
                },
                itemStyle: {
                    color: function(params) {
                        const val = params.data;
                        if (val >= 85) return '#22c55e';
                        if (val >= 50) return '#f59e0b';
                        return '#ef4444';
                    },
                    borderColor: '#ffffff',
                    borderWidth: 2
                },
                areaStyle: {
                    color: {
                        type: 'linear',
                        x: 0, y: 0, x2: 0, y2: 1,
                        colorStops: [
                            { offset: 0, color: 'rgba(34, 197, 94, 0.4)' },
                            { offset: 0.35, color: 'rgba(245, 158, 11, 0.3)' },
                            { offset: 0.5, color: 'rgba(239, 68, 68, 0.2)' },
                            { offset: 1, color: 'rgba(239, 68, 68, 0.1)' }
                        ]
                    }
                },
                markLine: {
                    silent: true,
                    symbol: 'none',
                    data: [
                        {
                            yAxis: 85,
                            lineStyle: { color: '#22c55e', type: 'dashed', width: 2 },
                            label: {
                                formatter: '85% Safe',
                                position: 'end',
                                fontSize: 10,
                                color: '#22c55e'
                            }
                        },
                        {
                            yAxis: 50,
                            lineStyle: { color: '#ef4444', type: 'dashed', width: 2 },
                            label: {
                                formatter: '50% Loss Zone',
                                position: 'end',
                                fontSize: 10,
                                color: '#ef4444'
                            }
                        }
                    ]
                },
                markArea: {
                    silent: true,
                    data: [[
                        { yAxis: 0, itemStyle: { color: 'rgba(239, 68, 68, 0.08)' } },
                        { yAxis: 50 }
                    ]],
                    label: {
                        show: true,
                        position: 'insideBottom',
                        formatter: 'LOSS ZONE',
                        fontSize: 10,
                        color: '#ef4444',
                        fontWeight: 'bold'
                    }
                }
            }
        ]
    };

    profitBreakEvenChart.setOption(option);

    // Handle resize
    window.addEventListener('resize', () => {
        if (profitBreakEvenChart) {
            profitBreakEvenChart.resize();
        }
    });
}

/**
 * Update slot selection for break-even chart.
 * @param {string} slot - New slot selection
 */
function updateBreakEvenSlot(slot) {
    profitSelectedSlot = slot;
    if (profitabilityData?.break_even_curves) {
        renderBreakEvenChart(profitabilityData.break_even_curves, slot);
        renderProfitabilityKPIs(profitabilityData);
    }
}

/**
 * Dispose all profitability charts to prevent memory leaks.
 */
function disposeProfitabilityCharts() {
    if (profitBreakEvenChart) {
        profitBreakEvenChart.dispose();
        profitBreakEvenChart = null;
    }
    profitabilityData = null;
    profitSelectedSlot = null;
    profitSelectedDiscount = null;
}

// Export functions to global scope
window.loadProfitabilityCharts = loadProfitabilityCharts;
window.renderBreakEvenChart = renderBreakEvenChart;
window.updateBreakEvenSlot = updateBreakEvenSlot;
window.disposeProfitabilityCharts = disposeProfitabilityCharts;

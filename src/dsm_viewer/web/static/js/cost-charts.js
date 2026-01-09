/**
 * Cost Charts - Supplementary Visualizations for Cost Analysis
 *
 * This module provides margin analysis and waterfall charts.
 * Primary profitability visualizations are in profitability-charts.js
 */

// Module state (prefixed to avoid conflicts with other chart modules)
let costChartData = null;
let costCurrentExecution = null;
let costCurrentSlot = null;
let costCurrentDiscount = null;

// Chart instances (simplified - only margin and waterfall)
let costMarginChart = null;
let costWaterfallChart = null;

/**
 * Load cost analysis data from API and render all charts
 * @param {string} execution - The execution path identifier
 * @param {string|null} slot - Optional slot filter for KPIs (not for comparison chart)
 * @param {number|null} discount - Optional discount percentage
 */
function loadCostCharts(execution, slot = null, discount = null) {
    costCurrentExecution = execution;
    costCurrentSlot = slot;
    costCurrentDiscount = discount;

    // Always fetch all slots for comparison chart
    const url = `/api/chart/cost-analysis/${execution}`;

    console.log('Fetching cost data from:', url);

    fetch(url)
        .then(response => {
            console.log('Cost API response status:', response.status);
            return response.json();
        })
        .then(data => {
            console.log('Cost API data:', data);
            if (data.error) {
                showCostError(data.error);
                return;
            }
            costChartData = data;
            renderAllCostCharts(data, slot, discount);
        })
        .catch(error => {
            console.error('Cost chart error:', error);
            showCostError('Error loading cost data');
        });
}

/**
 * Show error message in chart containers
 * @param {string} message - Error message to display
 */
function showCostError(message) {
    const containers = [
        'margin-analysis-chart',
        'cost-waterfall-chart'
    ];
    containers.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.innerHTML = `<div class="flex items-center justify-center h-full text-ink-400">
                <p class="text-sm">${message}</p>
            </div>`;
        }
    });
}

/**
 * Render all cost charts (margin analysis and waterfall)
 * @param {Object} data - Cost analysis data from API
 * @param {string|null} selectedSlot - Selected slot key for detail charts
 * @param {number|null} discount - Selected discount percentage
 */
function renderAllCostCharts(data, selectedSlot, discount) {
    // Use selected slot or first available for detail charts
    const slotKeys = Object.keys(data.slots);
    const slotKey = selectedSlot && data.slots[selectedSlot] ? selectedSlot : slotKeys[0];
    const slotData = data.slots[slotKey];

    if (slotData) {
        renderCostWaterfall(slotData);
    }

    if (data.margin_curve && data.margin_curve.length > 0) {
        renderMarginAnalysis(data.margin_curve, discount);
    }
}

/**
 * Render margin analysis line chart (profit probability vs discount)
 * @param {Array} marginCurve - Margin curve data points
 * @param {number|null} selectedDiscount - Currently selected discount
 */
function renderMarginAnalysis(marginCurve, selectedDiscount) {
    const container = document.getElementById('margin-analysis-chart');
    if (!container || typeof echarts === 'undefined') return;

    container.innerHTML = '';
    costMarginChart = echarts.init(container);

    const discounts = marginCurve.map(d => d.discount_pct + '%');
    // profit_probability is 0-1 decimal, convert to 0-100 percentage
    const profitProb = marginCurve.map(d => (d.profit_probability || 0) * 100);
    const isSafe = marginCurve.map(d => d.is_safe);

    // Find max safe discount
    const maxSafeIdx = isSafe.lastIndexOf(true);
    const maxSafeDiscount = maxSafeIdx >= 0 ? marginCurve[maxSafeIdx].discount_pct : 0;

    const option = {
        tooltip: {
            trigger: 'axis',
            backgroundColor: 'rgba(255, 255, 255, 0.98)',
            borderColor: '#e5e7eb',
            borderWidth: 1,
            textStyle: { color: '#374151' },
            formatter: function(params) {
                const idx = params[0].dataIndex;
                const d = marginCurve[idx];
                const safe = d.is_safe ? 'Safe' : 'Risky';
                const safeColor = d.is_safe ? 'text-green-600' : 'text-red-600';
                // profit_probability is 0-1 decimal, convert to percentage
                const probPct = (d.profit_probability || 0) * 100;
                return `<div class="p-1">
                    <div class="font-medium text-ink-800">${d.discount_pct}% Discount</div>
                    <div class="space-y-1 text-sm mt-1">
                        <div class="flex justify-between gap-4">
                            <span class="text-ink-500">Profit Probability:</span>
                            <span class="font-mono font-medium">${probPct.toFixed(0)}%</span>
                        </div>
                        <div class="flex justify-between gap-4">
                            <span class="text-ink-500">Effective Rate:</span>
                            <span class="font-mono">$${(d.effective_rate || 0).toFixed(0)}/hr</span>
                        </div>
                        <div class="flex justify-between gap-4">
                            <span class="text-ink-500">Status:</span>
                            <span class="${safeColor} font-medium">${safe}</span>
                        </div>
                    </div>
                </div>`;
            }
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '3%',
            top: '15%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            data: discounts,
            name: 'Discount',
            nameLocation: 'middle',
            nameGap: 25,
            nameTextStyle: { color: '#6b7280' },
            axisLine: { lineStyle: { color: '#e5e7eb' } },
            axisLabel: { color: '#374151' }
        },
        yAxis: {
            type: 'value',
            name: 'Profit Probability (%)',
            min: 0,
            max: 100,
            nameTextStyle: { color: '#6b7280' },
            axisLine: { lineStyle: { color: '#e5e7eb' } },
            axisLabel: { color: '#374151' },
            splitLine: { lineStyle: { color: '#f3f4f6', type: 'dashed' } }
        },
        visualMap: {
            show: false,
            pieces: [
                { gte: 85, color: '#22c55e' },
                { gte: 50, lt: 85, color: '#f59e0b' },
                { lt: 50, color: '#ef4444' }
            ]
        },
        markLine: maxSafeIdx >= 0 ? {
            silent: true,
            data: [{
                xAxis: maxSafeIdx,
                lineStyle: { color: '#22c55e', type: 'dashed', width: 2 },
                label: {
                    formatter: `Max Safe: ${maxSafeDiscount}%`,
                    position: 'end',
                    color: '#22c55e'
                }
            }]
        } : undefined,
        series: [{
            type: 'line',
            data: profitProb,
            smooth: true,
            symbol: 'circle',
            symbolSize: 8,
            lineStyle: { width: 3 },
            areaStyle: {
                color: {
                    type: 'linear',
                    x: 0, y: 0, x2: 0, y2: 1,
                    colorStops: [
                        { offset: 0, color: 'rgba(34, 197, 94, 0.3)' },
                        { offset: 0.5, color: 'rgba(245, 158, 11, 0.2)' },
                        { offset: 1, color: 'rgba(239, 68, 68, 0.1)' }
                    ]
                }
            },
            markLine: {
                silent: true,
                data: [
                    {
                        yAxis: 85,
                        lineStyle: { color: '#22c55e', type: 'dotted' },
                        label: { formatter: '85% Safe', color: '#22c55e', fontSize: 10 }
                    },
                    {
                        yAxis: 50,
                        lineStyle: { color: '#ef4444', type: 'dotted' },
                        label: { formatter: '50% Risky', color: '#ef4444', fontSize: 10 }
                    }
                ]
            }
        }]
    };

    costMarginChart.setOption(option);
    window.addEventListener('resize', () => costMarginChart?.resize());
}

/**
 * Render cost waterfall chart
 * @param {Object} slotData - Slot cost data with waterfall breakdown
 */
function renderCostWaterfall(slotData) {
    const container = document.getElementById('cost-waterfall-chart');
    if (!container || typeof echarts === 'undefined' || !slotData.waterfall) return;

    container.innerHTML = '';
    costWaterfallChart = echarts.init(container);

    const categories = slotData.waterfall.map(w => w.name);
    const values = slotData.waterfall.map(w => w.value);

    // Build waterfall data with running totals
    const waterfallData = [];
    const totalCost = slotData.cost.p85;

    // For waterfall, first 4 items are incremental, last is total
    values.forEach((val, idx) => {
        if (idx < values.length - 1) {
            // Intermediate steps - show as info bars
            waterfallData.push({
                value: val,
                itemStyle: { color: '#64748b' }
            });
        } else {
            // Total - show in accent color
            waterfallData.push({
                value: val,
                itemStyle: { color: '#3b82f6' }
            });
        }
    });

    const option = {
        tooltip: {
            trigger: 'axis',
            backgroundColor: 'rgba(255, 255, 255, 0.98)',
            borderColor: '#e5e7eb',
            borderWidth: 1,
            textStyle: { color: '#374151' },
            formatter: function(params) {
                const p = params[0];
                const idx = p.dataIndex;
                const w = slotData.waterfall[idx];
                const isTotal = idx === slotData.waterfall.length - 1;
                const unit = idx < 2 ? '' : '$';
                const formatted = idx < 2
                    ? w.value.toLocaleString()
                    : '$' + w.value.toLocaleString();
                return `<div class="p-1">
                    <div class="font-medium text-ink-800">${w.name}</div>
                    <div class="text-sm mt-1">
                        <span class="font-mono font-medium">${formatted}</span>
                        ${isTotal ? ' <span class="text-ink-400">(P85 estimate)</span>' : ''}
                    </div>
                </div>`;
            }
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '3%',
            top: '10%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            data: categories,
            axisLine: { lineStyle: { color: '#e5e7eb' } },
            axisLabel: {
                color: '#374151',
                rotate: 15,
                fontSize: 11
            }
        },
        yAxis: {
            type: 'value',
            axisLine: { lineStyle: { color: '#e5e7eb' } },
            axisLabel: {
                color: '#374151',
                formatter: v => {
                    if (v >= 1000) return (v / 1000).toFixed(0) + 'k';
                    return v;
                }
            },
            splitLine: { lineStyle: { color: '#f3f4f6', type: 'dashed' } }
        },
        series: [{
            type: 'bar',
            data: waterfallData,
            barWidth: '60%',
            label: {
                show: true,
                position: 'top',
                formatter: function(p) {
                    const idx = p.dataIndex;
                    if (idx < 2) return p.value.toLocaleString();
                    return '$' + (p.value / 1000).toFixed(1) + 'k';
                },
                color: '#374151',
                fontSize: 11
            }
        }]
    };

    costWaterfallChart.setOption(option);
    window.addEventListener('resize', () => costWaterfallChart?.resize());
}

/**
 * Update cost charts when parameters change
 * @param {string} execution - Execution path
 * @param {string|null} slot - New slot value
 * @param {number|null} discount - New discount value
 */
function updateCostCharts(execution, slot, discount) {
    loadCostCharts(execution || costCurrentExecution, slot, discount);
}

/**
 * Dispose all chart instances
 */
function disposeCostCharts() {
    [costMarginChart, costWaterfallChart].forEach(chart => {
        if (chart) chart.dispose();
    });
    costMarginChart = null;
    costWaterfallChart = null;
}

// Export for use in templates
window.loadCostCharts = loadCostCharts;
window.updateCostCharts = updateCostCharts;
window.disposeCostCharts = disposeCostCharts;

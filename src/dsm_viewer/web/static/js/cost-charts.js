/**
 * Cost Charts - Dynamic Visualization for Cost Analysis Dashboard
 *
 * This module provides interactive ECharts visualizations for cost analysis
 * including cost distribution, margin analysis, and waterfall charts.
 */

// Module state (prefixed to avoid conflicts with other chart modules)
let costChartData = null;
let costCurrentExecution = null;
let costCurrentSlot = null;
let costCurrentDiscount = null;

// Chart instances
let costDistributionChart = null;
let costMarginChart = null;
let costWaterfallChart = null;
let costSlotComparisonChart = null;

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
            renderCostKPICards(data, slot, discount);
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
        'cost-distribution-chart',
        'margin-analysis-chart',
        'cost-waterfall-chart',
        'slot-comparison-chart'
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
 * Render all cost charts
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
        renderCostDistribution(slotData);
        renderCostWaterfall(slotData);
    }

    if (data.margin_curve && data.margin_curve.length > 0) {
        renderMarginAnalysis(data.margin_curve, discount);
    }

    // Always render slot comparison when we have 2+ slots
    if (slotKeys.length >= 2) {
        renderSlotComparison(data.slots, slotKey);
    }
}

/**
 * Render cost distribution bar chart (P50/P85/P95)
 * @param {Object} slotData - Slot cost data
 */
function renderCostDistribution(slotData) {
    const container = document.getElementById('cost-distribution-chart');
    if (!container || typeof echarts === 'undefined') return;

    container.innerHTML = '';
    costDistributionChart = echarts.init(container);

    const option = {
        tooltip: {
            trigger: 'axis',
            backgroundColor: 'rgba(255, 255, 255, 0.98)',
            borderColor: '#e5e7eb',
            borderWidth: 1,
            textStyle: { color: '#374151' },
            formatter: function(params) {
                const p = params[0];
                return `<div class="p-1">
                    <div class="font-medium text-ink-800">${p.name}</div>
                    <div class="text-sm mt-1">
                        <span class="text-ink-500">Cost:</span>
                        <span class="font-mono font-medium">$${p.value.toLocaleString()}</span>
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
            data: ['P50 (Median)', 'P85 (Planning)', 'P95 (Worst Case)'],
            axisLine: { lineStyle: { color: '#e5e7eb' } },
            axisLabel: { color: '#374151' }
        },
        yAxis: {
            type: 'value',
            name: 'Cost ($)',
            nameTextStyle: { color: '#6b7280' },
            axisLine: { lineStyle: { color: '#e5e7eb' } },
            axisLabel: {
                color: '#374151',
                formatter: v => '$' + (v / 1000).toFixed(0) + 'k'
            },
            splitLine: { lineStyle: { color: '#f3f4f6', type: 'dashed' } }
        },
        series: [{
            type: 'bar',
            data: [
                { value: slotData.cost.p50, itemStyle: { color: '#22c55e' } },
                { value: slotData.cost.p85, itemStyle: { color: '#f59e0b' } },
                { value: slotData.cost.p95, itemStyle: { color: '#ef4444' } }
            ],
            barWidth: '50%',
            label: {
                show: true,
                position: 'top',
                formatter: p => '$' + (p.value / 1000).toFixed(1) + 'k',
                color: '#374151',
                fontWeight: 'bold'
            }
        }]
    };

    costDistributionChart.setOption(option);
    window.addEventListener('resize', () => costDistributionChart?.resize());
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
 * Render slot comparison chart
 * @param {Object} slots - All slots data
 * @param {string|null} selectedSlot - Currently selected slot to highlight
 */
function renderSlotComparison(slots, selectedSlot = null) {
    const container = document.getElementById('slot-comparison-chart');
    if (!container || typeof echarts === 'undefined') return;

    container.innerHTML = '';
    costSlotComparisonChart = echarts.init(container);

    const slotKeys = Object.keys(slots).sort((a, b) => parseInt(a) - parseInt(b));
    const categories = slotKeys.map(k => `Slot ${k}`);

    // Create data with highlighting for selected slot
    const p50Data = slotKeys.map(k => ({
        value: slots[k].cost.p50,
        itemStyle: {
            color: k === selectedSlot ? '#16a34a' : '#22c55e',
            borderColor: k === selectedSlot ? '#14532d' : 'transparent',
            borderWidth: k === selectedSlot ? 2 : 0
        }
    }));
    const p85Data = slotKeys.map(k => ({
        value: slots[k].cost.p85,
        itemStyle: {
            color: k === selectedSlot ? '#d97706' : '#f59e0b',
            borderColor: k === selectedSlot ? '#78350f' : 'transparent',
            borderWidth: k === selectedSlot ? 2 : 0
        }
    }));

    const option = {
        tooltip: {
            trigger: 'axis',
            backgroundColor: 'rgba(255, 255, 255, 0.98)',
            borderColor: '#e5e7eb',
            textStyle: { color: '#374151' },
            formatter: function(params) {
                const slotNum = params[0].axisValue.replace('Slot ', '');
                const isSelected = slotNum === selectedSlot;
                const p50 = params[0]?.value || 0;
                const p85 = params[1]?.value || 0;
                return `<div class="p-1">
                    <div class="font-medium text-ink-800">${params[0].axisValue}${isSelected ? ' (Selected)' : ''}</div>
                    <div class="space-y-1 text-sm mt-1">
                        <div class="flex justify-between gap-4">
                            <span style="color:#22c55e">●</span> P50 Cost:
                            <span class="font-mono">$${(p50/1000).toFixed(1)}k</span>
                        </div>
                        <div class="flex justify-between gap-4">
                            <span style="color:#f59e0b">●</span> P85 Cost:
                            <span class="font-mono">$${(p85/1000).toFixed(1)}k</span>
                        </div>
                    </div>
                </div>`;
            }
        },
        legend: {
            data: ['P50 Cost', 'P85 Cost'],
            bottom: 0,
            textStyle: { color: '#6b7280' }
        },
        grid: {
            left: '3%',
            right: '4%',
            bottom: '15%',
            top: '10%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            data: categories,
            axisLine: { lineStyle: { color: '#e5e7eb' } },
            axisLabel: {
                color: '#374151',
                formatter: function(value) {
                    const slotNum = value.replace('Slot ', '');
                    return slotNum === selectedSlot ? `{selected|${value}}` : value;
                },
                rich: {
                    selected: {
                        fontWeight: 'bold',
                        color: '#1f2937'
                    }
                }
            }
        },
        yAxis: {
            type: 'value',
            name: 'Cost ($)',
            nameTextStyle: { color: '#6b7280' },
            axisLabel: {
                color: '#374151',
                formatter: v => '$' + (v / 1000).toFixed(0) + 'k'
            },
            splitLine: { lineStyle: { color: '#f3f4f6', type: 'dashed' } }
        },
        series: [
            {
                name: 'P50 Cost',
                type: 'bar',
                data: p50Data
            },
            {
                name: 'P85 Cost',
                type: 'bar',
                data: p85Data
            }
        ]
    };

    costSlotComparisonChart.setOption(option);
    window.addEventListener('resize', () => costSlotComparisonChart?.resize());
}

/**
 * Render KPI cards with business explanations
 * @param {Object} data - Cost analysis data
 * @param {string|null} selectedSlot - Selected slot for KPIs
 * @param {number|null} discount - Selected discount
 */
function renderCostKPICards(data, selectedSlot, discount) {
    const container = document.getElementById('cost-kpi-cards');
    if (!container) return;

    // Use selected slot or first available
    const slotKeys = Object.keys(data.slots);
    const slotKey = selectedSlot && data.slots[selectedSlot] ? selectedSlot : slotKeys[0];
    const slotData = data.slots[slotKey];

    if (!slotData) {
        container.innerHTML = '<p class="text-ink-400">No cost data available</p>';
        return;
    }

    // Find discount data if available
    const discountData = discount !== null && data.margin_curve
        ? data.margin_curve.find(d => d.discount_pct === discount)
        : data.margin_curve?.[0];

    const effectiveRate = discountData?.effective_rate || 50;
    // profit_probability is 0-1 decimal, convert to percentage
    const profitProb = (discountData?.profit_probability || 0) * 100;
    const marginP85 = discountData?.margin_p85 || 0;
    const breakEvenRate = slotData.break_even_rate || 0;

    container.innerHTML = `
        <div class="bg-white border border-ink-200 p-4 rounded-lg">
            <div class="flex items-center gap-2 mb-2">
                <div class="w-2 h-2 rounded-full bg-blue-500"></div>
                <span class="text-xs text-ink-500 uppercase tracking-wider">Effective Rate</span>
            </div>
            <p class="text-2xl font-light text-ink-900">$${effectiveRate.toFixed(0)}<span class="text-sm text-ink-400">/hr</span></p>
            <p class="text-xs text-ink-400 mt-2 border-t border-ink-100 pt-2">
                Hourly rate after discount. This is what you effectively charge the client per hour of work.
            </p>
        </div>

        <div class="bg-white border border-ink-200 p-4 rounded-lg">
            <div class="flex items-center gap-2 mb-2">
                <div class="w-2 h-2 rounded-full bg-amber-500"></div>
                <span class="text-xs text-ink-500 uppercase tracking-wider">Cost P85</span>
            </div>
            <p class="text-2xl font-light text-ink-900">$${(slotData.cost.p85 / 1000).toFixed(1)}<span class="text-sm text-ink-400">k</span></p>
            <p class="text-xs text-ink-400 mt-2 border-t border-ink-100 pt-2">
                Expected cost at 85% confidence. Use this for budgeting - 85% of simulations cost less than this.
            </p>
        </div>

        <div class="bg-white border border-ink-200 p-4 rounded-lg">
            <div class="flex items-center gap-2 mb-2">
                <div class="w-2 h-2 rounded-full ${marginP85 >= 0 ? 'bg-green-500' : 'bg-red-500'}"></div>
                <span class="text-xs text-ink-500 uppercase tracking-wider">Margin P85</span>
            </div>
            <p class="text-2xl font-light ${marginP85 >= 0 ? 'text-green-600' : 'text-red-600'}">
                ${marginP85 >= 0 ? '+' : ''}$${(marginP85 / 1000).toFixed(1)}<span class="text-sm text-ink-400">k</span>
            </p>
            <p class="text-xs text-ink-400 mt-2 border-t border-ink-100 pt-2">
                Expected profit after costs. ${marginP85 < 0 ? 'Negative means loss risk at this discount.' : 'Positive indicates healthy margin.'}
            </p>
        </div>

        <div class="bg-white border border-ink-200 p-4 rounded-lg">
            <div class="flex items-center gap-2 mb-2">
                <div class="w-2 h-2 rounded-full ${profitProb >= 85 ? 'bg-green-500' : profitProb >= 50 ? 'bg-amber-500' : 'bg-red-500'}"></div>
                <span class="text-xs text-ink-500 uppercase tracking-wider">Profit Probability</span>
            </div>
            <p class="text-2xl font-light text-ink-900">${profitProb.toFixed(0)}<span class="text-sm text-ink-400">%</span></p>
            <p class="text-xs text-ink-400 mt-2 border-t border-ink-100 pt-2">
                Chance of profit at this discount. ${profitProb < 85 ? 'Below 85% is considered risky.' : 'Above 85% is safe for planning.'}
            </p>
        </div>

        <div class="bg-white border border-ink-200 p-4 rounded-lg">
            <div class="flex items-center gap-2 mb-2">
                <div class="w-2 h-2 rounded-full bg-purple-500"></div>
                <span class="text-xs text-ink-500 uppercase tracking-wider">Break-Even Rate</span>
            </div>
            <p class="text-2xl font-light text-ink-900">$${breakEvenRate.toFixed(0)}<span class="text-sm text-ink-400">/hr</span></p>
            <p class="text-xs text-ink-400 mt-2 border-t border-ink-100 pt-2">
                Minimum rate to cover costs. Charging below this guarantees a loss on the project.
            </p>
        </div>
    `;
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
    [costDistributionChart, costMarginChart, costWaterfallChart, costSlotComparisonChart].forEach(chart => {
        if (chart) chart.dispose();
    });
    costDistributionChart = null;
    costMarginChart = null;
    costWaterfallChart = null;
    costSlotComparisonChart = null;
}

// Export for use in templates
window.loadCostCharts = loadCostCharts;
window.updateCostCharts = updateCostCharts;
window.disposeCostCharts = disposeCostCharts;

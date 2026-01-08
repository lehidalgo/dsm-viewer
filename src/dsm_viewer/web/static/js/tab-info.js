/**
 * Tab Info Modal System
 *
 * Provides a reusable info icon + modal pattern for explaining tab content
 * to stakeholders. Each tab can display contextual help via a scrollable modal.
 */

const TabInfo = {
  /**
   * README content for each tab. HTML content is rendered in the modal body.
   * Keys match tab data-tab attributes.
   */
  content: {
    overview: {
      title: 'Overview',
      html: `
        <h3 class="text-sm font-medium text-ink-700 mb-2">Purpose</h3>
        <p class="text-ink-600 mb-4">The executive summary showing project cost, timeline, and risk at a glance.</p>

        <h3 class="text-sm font-medium text-ink-700 mb-2">What This Answers</h3>
        <ul class="list-disc list-inside text-ink-600 mb-4 space-y-1">
          <li>What's the bottom line on this project?</li>
          <li>How long will it take and how much will it cost?</li>
          <li>Is this project financially viable at the proposed discount?</li>
        </ul>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Key Metrics</h3>
        <div class="overflow-x-auto mb-4">
          <table class="min-w-full text-sm">
            <thead class="bg-ink-50">
              <tr>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Metric</th>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Meaning</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-ink-100">
              <tr><td class="px-3 py-2 text-ink-700">Duration P85</td><td class="px-3 py-2 text-ink-600">85% confidence delivery timeframe</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Cost P85</td><td class="px-3 py-2 text-ink-600">Internal cost at 85th percentile</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Margin</td><td class="px-3 py-2 text-ink-600">Revenue minus cost at selected discount</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Profit Probability</td><td class="px-3 py-2 text-ink-600">% of Monte Carlo runs profitable</td></tr>
            </tbody>
          </table>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Talk Track</h3>
        <blockquote class="border-l-2 border-ink-300 pl-4 text-ink-600 italic mb-4">
          "This project estimates X days at Y EUR internal cost. At Z% discount, we project
          W EUR margin with V% profit confidence. Our safe discount ceiling is U%."
        </blockquote>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Next Steps</h3>
        <p class="text-ink-600">
          <strong>Understand scope:</strong> Go to DSM tab &rarr;
          <strong>See timeline:</strong> Go to Gantt tab &rarr;
          <strong>Analyze costs:</strong> Go to Cost tab
        </p>
      `
    },

    dsm: {
      title: 'Design Structure Matrix (DSM)',
      html: `
        <h3 class="text-sm font-medium text-ink-700 mb-2">Purpose</h3>
        <p class="text-ink-600 mb-4">Visualize task dependencies to understand project complexity and identify iteration risks.</p>

        <h3 class="text-sm font-medium text-ink-700 mb-2">What This Answers</h3>
        <ul class="list-disc list-inside text-ink-600 mb-4 space-y-1">
          <li>How are tasks related to each other?</li>
          <li>Which tasks can run in parallel vs. sequentially?</li>
          <li>Where are potential feedback loops (rework risks)?</li>
        </ul>

        <h3 class="text-sm font-medium text-ink-700 mb-2">How to Read the Matrix</h3>
        <div class="bg-ink-50 p-3 mb-4 text-sm">
          <p class="mb-2"><strong class="text-ink-700">Feedforward (below diagonal):</strong> <span class="text-ink-600">Normal sequential dependencies.</span></p>
          <p class="mb-2"><strong class="text-ink-700">Feedback (above diagonal):</strong> <span class="text-ink-600">Iteration risk&mdash;potential rework cycles.</span></p>
          <p><strong class="text-ink-700">Clusters:</strong> <span class="text-ink-600">Shaded blocks represent tightly-coupled tasks.</span></p>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Key Metrics</h3>
        <div class="overflow-x-auto mb-4">
          <table class="min-w-full text-sm">
            <thead class="bg-ink-50">
              <tr>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Metric</th>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Meaning</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-ink-100">
              <tr><td class="px-3 py-2 text-ink-700">Total Tasks</td><td class="px-3 py-2 text-ink-600">Scope magnitude</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Dependencies</td><td class="px-3 py-2 text-ink-600">Complexity indicator</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Clusters</td><td class="px-3 py-2 text-ink-600">Natural work packages</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Feedback Loops</td><td class="px-3 py-2 text-ink-600">Iteration/rework risk</td></tr>
            </tbody>
          </table>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Talk Track</h3>
        <blockquote class="border-l-2 border-ink-300 pl-4 text-ink-600 italic">
          "The project contains X tasks with Y dependencies. We've identified Z clusters.
          There are W tasks with iteration risk. The torn matrix shows optimal execution order."
        </blockquote>
      `
    },

    gantt: {
      title: 'Gantt Chart (Timeline)',
      html: `
        <h3 class="text-sm font-medium text-ink-700 mb-2">Purpose</h3>
        <p class="text-ink-600 mb-4">Visualize the project timeline showing task durations, dependencies, and parallel work.</p>

        <h3 class="text-sm font-medium text-ink-700 mb-2">What This Answers</h3>
        <ul class="list-disc list-inside text-ink-600 mb-4 space-y-1">
          <li>How long will each task take?</li>
          <li>What's the critical path?</li>
          <li>Where can work happen in parallel?</li>
        </ul>

        <h3 class="text-sm font-medium text-ink-700 mb-2">View Options</h3>
        <div class="overflow-x-auto mb-4">
          <table class="min-w-full text-sm">
            <thead class="bg-ink-50">
              <tr>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Option</th>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Description</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-ink-100">
              <tr><td class="px-3 py-2 text-ink-700">Dependency Order</td><td class="px-3 py-2 text-ink-600">Tasks sorted by execution sequence</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Cluster Grouping</td><td class="px-3 py-2 text-ink-600">Tasks grouped by work cluster</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Cost Overlay</td><td class="px-3 py-2 text-ink-600">Bar width proportional to task cost</td></tr>
            </tbody>
          </table>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Duration Calculation</h3>
        <p class="text-ink-600 mb-4 font-mono text-xs bg-ink-50 p-2">
          PERT Duration = (Optimistic + 4&times;MostLikely + Pessimistic) / 6
        </p>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Talk Track</h3>
        <blockquote class="border-l-2 border-ink-300 pl-4 text-ink-600 italic">
          "The timeline shows X days total with tasks organized by dependency order.
          We have Y tasks that can run in parallel, reducing the critical path."
        </blockquote>
      `
    },

    cost: {
      title: 'Cost Analysis',
      html: `
        <h3 class="text-sm font-medium text-ink-700 mb-2">Purpose</h3>
        <p class="text-ink-600 mb-4">Break down internal delivery costs by component and compare across configurations.</p>

        <h3 class="text-sm font-medium text-ink-700 mb-2">What This Answers</h3>
        <ul class="list-disc list-inside text-ink-600 mb-4 space-y-1">
          <li>Why does this project cost what it costs?</li>
          <li>What's the split between labor and fixed costs?</li>
          <li>What discount levels are financially safe?</li>
        </ul>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Cost Calculation</h3>
        <div class="bg-ink-50 p-3 mb-4 text-sm font-mono">
          <p>1. Duration (P85) &rarr; Days</p>
          <p>2. Hours = Days &times; 8</p>
          <p>3. Labor Cost = Hours &times; Labor Rate</p>
          <p>4. Fixed Cost = Months &times; Fixed Monthly</p>
          <p>5. Total Cost = Labor + Fixed</p>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Percentile Interpretation</h3>
        <div class="overflow-x-auto mb-4">
          <table class="min-w-full text-sm">
            <thead class="bg-ink-50">
              <tr>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Percentile</th>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Use Case</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-ink-100">
              <tr><td class="px-3 py-2 text-ink-700">P50</td><td class="px-3 py-2 text-ink-600">Aggressive target</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">P85</td><td class="px-3 py-2 text-ink-600">Commitment baseline</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">P95</td><td class="px-3 py-2 text-ink-600">Worst-case budget</td></tr>
            </tbody>
          </table>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Talk Track</h3>
        <blockquote class="border-l-2 border-ink-300 pl-4 text-ink-600 italic">
          "Internal cost at P85 is X EUR, comprising Y EUR in labor and Z EUR in fixed costs.
          We can offer up to W% discount while maintaining 85% profit confidence."
        </blockquote>
      `
    },

    pricing: {
      title: 'Pricing Analysis',
      html: `
        <h3 class="text-sm font-medium text-ink-700 mb-2">Purpose</h3>
        <p class="text-ink-600 mb-4">Determine optimal fixed-price quotes balancing profitability risk against competitive pricing.</p>

        <h3 class="text-sm font-medium text-ink-700 mb-2">What This Answers</h3>
        <ul class="list-disc list-inside text-ink-600 mb-4 space-y-1">
          <li>What should we quote for this project?</li>
          <li>What's the minimum viable price?</li>
          <li>What price gives the best risk/reward balance?</li>
        </ul>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Price Points Explained</h3>
        <div class="overflow-x-auto mb-4">
          <table class="min-w-full text-sm">
            <thead class="bg-ink-50">
              <tr>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Type</th>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Definition</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-ink-100">
              <tr><td class="px-3 py-2 text-ink-700">Minimum Viable</td><td class="px-3 py-2 text-ink-600">Covers P85 cost (break-even)</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Safe Price</td><td class="px-3 py-2 text-ink-600">Max 5% loss probability</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Target Price</td><td class="px-3 py-2 text-ink-600">Achieves 30% margin target</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Optimal Price</td><td class="px-3 py-2 text-ink-600">Best risk/reward balance</td></tr>
            </tbody>
          </table>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Reading the Charts</h3>
        <p class="text-ink-600 mb-4">
          <strong>Price vs Loss Probability:</strong> Shows how loss risk decreases as price increases.
          Green dashed line at 5% is the "safe" threshold.
        </p>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Talk Track</h3>
        <blockquote class="border-l-2 border-ink-300 pl-4 text-ink-600 italic">
          "Minimum viable price is X EUR. Safe price at 5% loss risk is Y EUR.
          I recommend Z EUR as the optimal balance of risk and reward."
        </blockquote>
      `
    },

    whatif: {
      title: 'What-If Analysis',
      html: `
        <h3 class="text-sm font-medium text-ink-700 mb-2">Purpose</h3>
        <p class="text-ink-600 mb-4">Test alternative scenarios by adjusting parameters without modifying original analysis.</p>

        <h3 class="text-sm font-medium text-ink-700 mb-2">What This Answers</h3>
        <ul class="list-disc list-inside text-ink-600 mb-4 space-y-1">
          <li>How does adding developers affect duration and cost?</li>
          <li>What if our labor rate changes?</li>
          <li>How sensitive is the project to pricing assumptions?</li>
        </ul>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Adjustable Parameters</h3>
        <div class="bg-ink-50 p-3 mb-4 text-sm">
          <p class="mb-1"><strong class="text-ink-700">Team:</strong> <span class="text-ink-600">Developers, Hours/Week, Focus Factor</span></p>
          <p class="mb-1"><strong class="text-ink-700">Costs:</strong> <span class="text-ink-600">Labor Rate, Fixed Monthly</span></p>
          <p><strong class="text-ink-700">Pricing:</strong> <span class="text-ink-600">Market Rate, Target Margin, Max Loss Risk</span></p>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">How to Use</h3>
        <ol class="list-decimal list-inside text-ink-600 mb-4 space-y-1">
          <li>Adjust sliders and inputs in the left panel</li>
          <li>Click "Calculate What-If"</li>
          <li>Compare Original vs What-If results</li>
          <li>Note the delta (change) for each metric</li>
        </ol>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Talk Track</h3>
        <blockquote class="border-l-2 border-ink-300 pl-4 text-ink-600 italic">
          "If we add X developers, duration drops to Y days but cost increases to Z EUR.
          The optimal price becomes W EUR, a V EUR difference."
        </blockquote>
      `
    }
  },

  /**
   * Open the info modal for a specific tab
   * @param {string} tabId - The tab identifier (e.g., 'overview', 'dsm')
   */
  open(tabId) {
    const content = this.content[tabId];
    if (!content) {
      console.warn(`No info content for tab: ${tabId}`);
      return;
    }

    // Create modal overlay
    const overlay = document.createElement('div');
    overlay.className = 'fixed inset-0 bg-black/40 flex items-center justify-center z-50';
    overlay.id = 'tab-info-modal';

    overlay.innerHTML = `
      <div class="bg-white border border-ink-200 max-w-xl w-[90%] max-h-[80vh] flex flex-col">
        <div class="px-5 py-4 border-b border-ink-200 flex items-center justify-between flex-shrink-0">
          <h2 class="text-lg font-medium text-ink-900">How to Read: ${content.title}</h2>
          <button onclick="TabInfo.close()" class="text-ink-400 hover:text-ink-600 p-1">
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
            </svg>
          </button>
        </div>
        <div class="px-5 py-4 overflow-y-auto flex-grow">
          ${content.html}
        </div>
        <div class="px-5 py-3 border-t border-ink-100 bg-ink-50 flex-shrink-0">
          <p class="text-xs text-ink-500">Press ESC or click outside to close</p>
        </div>
      </div>
    `;

    // Close on overlay click
    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) this.close();
    });

    document.body.appendChild(overlay);
    document.addEventListener('keydown', this._handleEsc);

    // Prevent body scroll
    document.body.style.overflow = 'hidden';
  },

  /**
   * Close the info modal
   */
  close() {
    const modal = document.getElementById('tab-info-modal');
    if (modal) {
      modal.remove();
      document.removeEventListener('keydown', this._handleEsc);
      document.body.style.overflow = '';
    }
  },

  /**
   * Handle ESC key to close modal
   * @private
   */
  _handleEsc(e) {
    if (e.key === 'Escape') TabInfo.close();
  },

  /**
   * Initialize info buttons for all tabs
   * Call this after tab navigation is loaded
   */
  init() {
    // Add info button to tab header if not present
    const tabsContainer = document.getElementById('dashboard-tabs');
    if (!tabsContainer) return;

    // Create info button if it doesn't exist
    let infoBtn = document.getElementById('tab-info-btn');
    if (!infoBtn) {
      infoBtn = document.createElement('button');
      infoBtn.id = 'tab-info-btn';
      infoBtn.className = 'ml-auto px-3 py-2 text-ink-400 hover:text-ink-600 flex items-center gap-1';
      infoBtn.innerHTML = `
        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
        </svg>
        <span class="text-xs">Info</span>
      `;
      infoBtn.onclick = () => {
        const activeTab = document.querySelector('.dashboard-tab.border-ink-800');
        const tabId = activeTab?.dataset.tab || 'overview';
        TabInfo.open(tabId);
      };
      tabsContainer.appendChild(infoBtn);
    }
  }
};

// Auto-initialize when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => TabInfo.init());
} else {
  // DOM already loaded (e.g., HTMX partial load)
  setTimeout(() => TabInfo.init(), 100);
}

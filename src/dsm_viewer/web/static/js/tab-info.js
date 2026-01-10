/**
 * Tab Info Modal System
 *
 * Provides comprehensive help for each tab explaining what it shows,
 * how to read it, and how it fits into the stakeholder narrative.
 *
 * Tab Flow: Overview → Timeline → Costs → Pricing → Scenarios
 */

const TabInfo = {
  /**
   * README content for each tab. HTML content is rendered in the modal body.
   * Keys match tab data-tab attributes.
   */
  content: {
    overview: {
      title: 'Overview - Executive Dashboard Guide',
      html: `
        <div class="space-y-5">
          <!-- The Core Narrative -->
          <div class="bg-accent-50 border border-accent-200 p-4">
            <h3 class="text-sm font-semibold text-accent-800 mb-2">The Executive Narrative</h3>
            <blockquote class="text-accent-700 italic">
              "We're in control: here's what gets delivered, how long it takes, what it costs, the #1 risk, and what we need from you."
            </blockquote>
          </div>

          <!-- Purpose -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Purpose of This Page</h3>
            <p class="text-ink-600 text-sm">
              The Overview is designed for <strong>executive decision-making</strong>, not technical deep-dives.
              Every element answers one of six questions that stakeholders care about most:
            </p>
          </div>

          <!-- Value Criteria -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">What Matters to Stakeholders</h3>
            <div class="overflow-x-auto">
              <table class="min-w-full text-sm">
                <thead class="bg-ink-50">
                  <tr>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Question</th>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Element</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-ink-100">
                  <tr><td class="px-3 py-2 text-ink-700">When will we see it working?</td><td class="px-3 py-2 text-ink-600">Next Deliverable (Hero Card)</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">How confident are these dates?</td><td class="px-3 py-2 text-ink-600">Delivery P50/P85 Estimates</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">What could go wrong?</td><td class="px-3 py-2 text-ink-600">Risk Banner + Mitigation</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">What decisions do you need from me?</td><td class="px-3 py-2 text-ink-600">Today's Decisions</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">What's the investment?</td><td class="px-3 py-2 text-ink-600">Price/Budget Card</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">What do you need from us?</td><td class="px-3 py-2 text-ink-600">Dependencies List</td></tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Reading Order -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Recommended Reading Order</h3>
            <ol class="text-sm text-ink-600 space-y-3">
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">1</span>
                <div>
                  <strong class="text-ink-700">Next Deliverable (Hero)</strong><br/>
                  <span class="text-ink-500">Start here. The date of the first working demo is your best sales hook. It answers "When will we see something?" and reduces anxiety immediately.</span>
                </div>
              </li>
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">2</span>
                <div>
                  <strong class="text-ink-700">Delivery Estimates (P50/P85)</strong><br/>
                  <span class="text-ink-500">Stakeholders buy certainty, not a single number. A range with confidence levels looks credible and mature&mdash;not like sales optimism.</span>
                </div>
              </li>
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">3</span>
                <div>
                  <strong class="text-ink-700">Risk Banner</strong><br/>
                  <span class="text-ink-500">A risk creates tension; without mitigation it creates fear. With mitigation, it communicates control. Always pair risk with the active mitigation.</span>
                </div>
              </li>
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">4</span>
                <div>
                  <strong class="text-ink-700">Today's Decisions</strong><br/>
                  <span class="text-ink-500">This turns the dashboard into a closing tool. Meetings should end with decisions, not "we'll review later." Each decision shows its impact on time/cost/risk.</span>
                </div>
              </li>
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">5</span>
                <div>
                  <strong class="text-ink-700">Investment/Budget</strong><br/>
                  <span class="text-ink-500">Price is unavoidable. Better to contextualize it ("recommended balance of risk/value") than hide it. The budget reflects the selected scenario.</span>
                </div>
              </li>
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">6</span>
                <div>
                  <strong class="text-ink-700">Dependencies</strong><br/>
                  <span class="text-ink-500">The cleanest way to say "to hit these dates, we need X from you" without sounding defensive. Prevents blockers before they happen.</span>
                </div>
              </li>
            </ol>
          </div>

          <!-- Key Metrics -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Understanding the Metrics</h3>
            <div class="overflow-x-auto">
              <table class="min-w-full text-sm">
                <thead class="bg-ink-50">
                  <tr>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Metric</th>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">What It Means</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-ink-100">
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">P50 (Optimistic)</td>
                    <td class="px-3 py-2 text-ink-600">50% chance we finish by this date. Use for aggressive planning.</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">P85 (Commitment)</td>
                    <td class="px-3 py-2 text-ink-600">85% confidence. This is the number to commit to stakeholders.</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Days Remaining</td>
                    <td class="px-3 py-2 text-ink-600">Business days until the next deliverable milestone.</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Impact Chips</td>
                    <td class="px-3 py-2 text-ink-600">+2 weeks = schedule impact, +€ = cost impact, ↓ risk = risk reduction.</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Visual Cues -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Visual Status Indicators</h3>
            <div class="grid grid-cols-1 gap-2 text-sm">
              <div class="flex items-center gap-2 p-2 bg-positive-50 border border-positive-200">
                <span class="w-3 h-3 rounded-full bg-positive-500"></span>
                <span class="text-positive-700"><strong>Green:</strong> On track, no action needed</span>
              </div>
              <div class="flex items-center gap-2 p-2 bg-amber-50 border border-amber-200">
                <span class="w-3 h-3 rounded-full bg-amber-500"></span>
                <span class="text-amber-700"><strong>Yellow:</strong> At risk, attention required</span>
              </div>
              <div class="flex items-center gap-2 p-2 bg-red-50 border border-red-200">
                <span class="w-3 h-3 rounded-full bg-red-500"></span>
                <span class="text-red-700"><strong>Red:</strong> Blocked or critical, immediate action</span>
              </div>
            </div>
          </div>

          <!-- Talk Track -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Stakeholder Talk Track</h3>
            <blockquote class="border-l-4 border-accent-300 bg-accent-50 pl-4 py-3 text-ink-700 italic text-sm">
              "Let me walk you through where we are. Our first working demo is scheduled for
              <strong>[DATE]</strong>, which is <strong>[X] days</strong> away. We're tracking
              delivery between <strong>[P50]</strong> and <strong>[P85]</strong> days total.
              <br/><br/>
              The main risk we're managing is <strong>[RISK]</strong>, and our mitigation is
              <strong>[MITIGATION]</strong>.
              <br/><br/>
              Before we continue, I need <strong>[N] decisions</strong> from you today&mdash;each
              one impacts our timeline. And to hit these dates, we need <strong>[X items]</strong>
              from your side by <strong>[DATES]</strong>."
            </blockquote>
          </div>

          <!-- What Clicks Through -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Interactive Elements</h3>
            <ul class="text-sm text-ink-600 space-y-2">
              <li class="flex items-start gap-2">
                <svg class="w-4 h-4 text-ink-400 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/>
                </svg>
                <span><strong>Click "Today's Decisions"</strong> to see all pending decisions with full context and impact analysis</span>
              </li>
              <li class="flex items-start gap-2">
                <svg class="w-4 h-4 text-ink-400 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/>
                </svg>
                <span><strong>Click "Dependencies"</strong> to see all external dependencies with owners and needed-by dates</span>
              </li>
              <li class="flex items-start gap-2">
                <svg class="w-4 h-4 text-ink-400 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/>
                </svg>
                <span><strong>Use the sidebar controls</strong> to adjust team size and discount to see scenario impacts</span>
              </li>
            </ul>
          </div>

          <!-- The 6-Element Summary -->
          <div class="bg-ink-50 border border-ink-200 p-4">
            <h3 class="text-sm font-medium text-ink-800 mb-2">The Minimum That Wins Deals</h3>
            <p class="text-xs text-ink-500 mb-3">If you only have 60 seconds, focus on these six elements:</p>
            <ol class="text-sm text-ink-600 space-y-1">
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">1</span>
                <span>Time-to-first-demo (when they see something working)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">2</span>
                <span>Delivery time P50/P85 (range = credibility)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">3</span>
                <span>#1 risk + mitigation (control, not fear)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">4</span>
                <span>Today's decisions (meetings end with actions)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">5</span>
                <span>Investment/budget (contextualized, not hidden)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">6</span>
                <span>Dependencies (what you need from them)</span>
              </li>
            </ol>
          </div>

          <!-- Navigation -->
          <div class="pt-2 border-t border-ink-200">
            <h3 class="text-sm font-medium text-ink-800 mb-2">Dashboard Navigation</h3>
            <p class="text-sm text-ink-600">
              <strong>This tab:</strong> Executive summary&mdash;the "what" and "so what"<br/>
              <strong>Next:</strong> <em>Timeline tab</em> &rarr; Shows the "how" (work structure and schedule)
            </p>
          </div>
        </div>
      `
    },

    timeline: {
      title: 'Timeline (Structure & Schedule)',
      html: `
        <h3 class="text-sm font-medium text-ink-700 mb-2">What This Tab Shows</h3>
        <p class="text-ink-600 mb-4">
          Combined view of work structure (DSM) and schedule (Gantt). The DSM sub-tab shows task
          dependencies and clusters, while the Gantt sub-tab shows the project timeline.
        </p>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Questions This Answers</h3>
        <ul class="list-disc list-inside text-ink-600 mb-4 space-y-1">
          <li>How are tasks related to each other?</li>
          <li>Which tasks can run in parallel vs. sequentially?</li>
          <li>Where are potential feedback loops (rework risks)?</li>
          <li>When will each phase/task complete?</li>
          <li>What's the critical path?</li>
        </ul>

        <h3 class="text-sm font-medium text-ink-700 mb-2">DSM Sub-Tab</h3>
        <div class="bg-ink-50 p-3 mb-4 text-sm">
          <p class="mb-2"><strong class="text-ink-700">Below Diagonal (Feedforward):</strong> <span class="text-ink-600">Normal sequential dependencies</span></p>
          <p class="mb-2"><strong class="text-ink-700">Above Diagonal (Feedback):</strong> <span class="text-ink-600">Iteration risk - may require rework</span></p>
          <p class="mb-2"><strong class="text-ink-700">Shaded Blocks:</strong> <span class="text-ink-600">Clusters of tightly-coupled tasks</span></p>
          <p><strong class="text-ink-700">Torn Matrix:</strong> <span class="text-ink-600">Optimized execution order</span></p>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Gantt Sub-Tab</h3>
        <div class="bg-ink-50 p-3 mb-4 text-sm">
          <p class="mb-2"><strong class="text-ink-700">Bar Length:</strong> <span class="text-ink-600">Task duration (PERT estimate)</span></p>
          <p class="mb-2"><strong class="text-ink-700">Bar Position:</strong> <span class="text-ink-600">Start/end dates based on dependencies</span></p>
          <p class="mb-2"><strong class="text-ink-700">Arrows/Links:</strong> <span class="text-ink-600">Task dependencies</span></p>
          <p><strong class="text-ink-700">Color Coding:</strong> <span class="text-ink-600">By cluster or phase</span></p>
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
              <tr><td class="px-3 py-2 text-ink-700">Dependencies</td><td class="px-3 py-2 text-ink-600">Task-to-task relationships</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Clusters</td><td class="px-3 py-2 text-ink-600">Groups of tightly-coupled tasks</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Feedback Loops</td><td class="px-3 py-2 text-ink-600">Dependencies above diagonal = iteration risk</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Total Duration</td><td class="px-3 py-2 text-ink-600">Calendar days at P85 confidence</td></tr>
            </tbody>
          </table>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">What to Look For</h3>
        <ul class="list-disc list-inside text-ink-600 mb-4 space-y-1">
          <li><span class="text-green-600">Healthy:</span> Few above-diagonal marks, good parallelization</li>
          <li><span class="text-amber-600">Caution:</span> Many cross-cluster deps, long sequential chains</li>
          <li><span class="text-red-600">Risk:</span> Many feedback loops, single critical path</li>
        </ul>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Talk Track</h3>
        <blockquote class="border-l-2 border-ink-300 pl-4 text-ink-600 italic mb-4">
          "Looking at how the work fits together, we have [X] tasks with [Y] dependencies
          organized into [Z] clusters. The timeline shows [W] days total duration with [V]
          developers working in parallel."
        </blockquote>

        <h3 class="text-sm font-medium text-ink-700 mb-2">How This Fits the Story</h3>
        <p class="text-ink-600">
          <strong>Previous:</strong> <em>Overview</em> showed what we're building.<br/>
          <strong>This tab:</strong> Shows how work is structured and when it happens.<br/>
          <strong>Next:</strong> <em>Costs</em> shows what it will cost &rarr;
        </p>
      `
    },

    costs: {
      title: 'Costs (Project Investment Analysis)',
      html: `
        <!-- DUAL NARRATIVE TAGLINES -->
        <div class="mb-4 p-3 bg-gradient-to-r from-ink-50 to-white border-l-2 border-blue-400">
          <p class="text-ink-700 font-medium">
            "Controlled, defensible investment: phased delivery, clear cost drivers, and separated operating variables."
          </p>
          <p class="text-ink-500 text-xs mt-1">
            Executive view: Investment transparency | Finance view: Cost structure accountability
          </p>
        </div>

        <!-- VALUE CRITERIA -->
        <h3 class="text-sm font-medium text-ink-700 mb-2">Five Value Criteria</h3>
        <div class="bg-ink-50 p-3 mb-4 text-sm">
          <ol class="list-decimal list-inside text-ink-600 space-y-1">
            <li><strong>Phased investment</strong> – see exactly where money goes in each project phase</li>
            <li><strong>Separated cost types</strong> – fixed delivery vs. variable operating costs clearly distinguished</li>
            <li><strong>Cost driver transparency</strong> – understand what factors drive the total investment</li>
            <li><strong>Optimization levers</strong> – know what trade-offs exist to reduce costs if needed</li>
            <li><strong>ROI justification</strong> – compare investment against manual alternatives</li>
          </ol>
        </div>

        <!-- 6 PRIORITIZED ELEMENTS -->
        <h3 class="text-sm font-medium text-ink-700 mb-2">Six Elements That Answer Cost Questions</h3>
        <div class="space-y-3 mb-4">

          <!-- Element 1: Cost by Phase -->
          <div class="border-l-2 border-blue-400 pl-3">
            <p class="text-ink-700 font-medium">1. Cost by Phase (Discovery → MVP → Hardening → Deploy)</p>
            <p class="text-ink-600 text-xs">
              <strong>Why:</strong> Shows budget allocation across delivery phases – where is the investment concentrated?
            </p>
            <p class="text-ink-500 text-xs mt-1">
              <strong>Visual:</strong> Horizontal stacked bar chart showing phase contributions
            </p>
          </div>

          <!-- Element 2: Fixed vs Variable -->
          <div class="border-l-2 border-green-400 pl-3">
            <p class="text-ink-700 font-medium">2. Fixed vs. Variable Costs (CAPEX vs OPEX)</p>
            <p class="text-ink-600 text-xs">
              <strong>Why:</strong> Separates one-time delivery investment from ongoing operating costs
            </p>
            <p class="text-ink-500 text-xs mt-1">
              <strong>Visual:</strong> Two-column comparison showing "you pay once" vs. "you pay monthly"
            </p>
          </div>

          <!-- Element 3: Cost Drivers Waterfall -->
          <div class="border-l-2 border-amber-400 pl-3">
            <p class="text-ink-700 font-medium">3. Cost Drivers Waterfall</p>
            <p class="text-ink-600 text-xs">
              <strong>Why:</strong> Shows the build-up from effort to total cost – what drives the investment
            </p>
            <p class="text-ink-500 text-xs mt-1">
              <strong>Visual:</strong> Waterfall chart: Effort Hours → Labor Cost → Infrastructure → Total
            </p>
          </div>

          <!-- Element 4: Optimization Options -->
          <div class="border-l-2 border-purple-400 pl-3">
            <p class="text-ink-700 font-medium">4. Optimization Options (−10%, −20% with trade-offs)</p>
            <p class="text-ink-600 text-xs">
              <strong>Why:</strong> Shows concrete levers to reduce cost if budget is constrained
            </p>
            <p class="text-ink-500 text-xs mt-1">
              <strong>Visual:</strong> Table with optimization scenarios, savings, and trade-off warnings
            </p>
          </div>

          <!-- Element 5: ROI Comparison -->
          <div class="border-l-2 border-red-400 pl-3">
            <p class="text-ink-700 font-medium">5. ROI Comparison (Manual Cost vs. Project Investment)</p>
            <p class="text-ink-600 text-xs">
              <strong>Why:</strong> Justifies the investment by comparing to status quo manual effort
            </p>
            <p class="text-ink-500 text-xs mt-1">
              <strong>Visual:</strong> Side-by-side comparison with payback period calculation
            </p>
          </div>

          <!-- Element 6: Assumptions -->
          <div class="border-l-2 border-ink-300 pl-3">
            <p class="text-ink-700 font-medium">6. Key Assumptions (Collapsible)</p>
            <p class="text-ink-600 text-xs">
              <strong>Why:</strong> Provides transparency on calculation basis without cluttering the view
            </p>
            <p class="text-ink-500 text-xs mt-1">
              <strong>Visual:</strong> Expandable section with rate assumptions, phase distribution ratios
            </p>
          </div>
        </div>

        <!-- PRIMARY VS DRILL-DOWN -->
        <h3 class="text-sm font-medium text-ink-700 mb-2">Primary vs. Drill-Down</h3>
        <div class="overflow-x-auto mb-4">
          <table class="min-w-full text-sm">
            <thead class="bg-ink-50">
              <tr>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Primary (Stakeholder)</th>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Drill-Down (Developer)</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-ink-100">
              <tr>
                <td class="px-3 py-2 text-ink-600">Total Investment (P85)</td>
                <td class="px-3 py-2 text-ink-600">Monte Carlo cost distribution</td>
              </tr>
              <tr>
                <td class="px-3 py-2 text-ink-600">Phase breakdown chart</td>
                <td class="px-3 py-2 text-ink-600">Break-even analysis</td>
              </tr>
              <tr>
                <td class="px-3 py-2 text-ink-600">Fixed vs. Variable split</td>
                <td class="px-3 py-2 text-ink-600">Margin analysis curves</td>
              </tr>
              <tr>
                <td class="px-3 py-2 text-ink-600">Optimization table</td>
                <td class="px-3 py-2 text-ink-600">Discount viability tables</td>
              </tr>
              <tr>
                <td class="px-3 py-2 text-ink-600">ROI comparison</td>
                <td class="px-3 py-2 text-ink-600">Cost calculation formulas</td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- KEY METRICS -->
        <h3 class="text-sm font-medium text-ink-700 mb-2">Key Metrics Reference</h3>
        <div class="overflow-x-auto mb-4">
          <table class="min-w-full text-sm">
            <thead class="bg-ink-50">
              <tr>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Metric</th>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Meaning</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-ink-100">
              <tr><td class="px-3 py-2 text-ink-700">Investment P50</td><td class="px-3 py-2 text-ink-600">Expected cost (50% of simulations below this)</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Investment P85</td><td class="px-3 py-2 text-ink-600">Budget commitment (85% confidence)</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Fixed Delivery</td><td class="px-3 py-2 text-ink-600">One-time project cost (CAPEX)</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Variable Operating</td><td class="px-3 py-2 text-ink-600">Ongoing monthly cost (OPEX)</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Payback Period</td><td class="px-3 py-2 text-ink-600">Months until investment is recovered vs. manual</td></tr>
            </tbody>
          </table>
        </div>

        <!-- TALK TRACK -->
        <h3 class="text-sm font-medium text-ink-700 mb-2">Talk Track</h3>
        <blockquote class="border-l-2 border-blue-400 pl-4 text-ink-600 italic mb-4">
          "The total project investment is [X] EUR at P85 confidence. This breaks down across
          four phases: Discovery accounts for [Y]%, MVP delivery [Z]%, hardening [A]%, and
          deployment [B]%. The investment separates into [fixed] EUR one-time delivery cost
          versus [variable] EUR monthly operating budget. If budget is constrained, we have
          optimization options that could reduce investment by 10-20% with defined trade-offs.
          Compared to the manual alternative costing [manual] EUR annually, this investment
          pays back in [N] months."
        </blockquote>

        <!-- HOW THIS FITS -->
        <h3 class="text-sm font-medium text-ink-700 mb-2">How This Fits the Story</h3>
        <p class="text-ink-600 mb-4">
          <strong>Previous:</strong> <em>Timeline</em> showed structure and schedule.<br/>
          <strong>This tab:</strong> Shows what the investment buys and how it's structured.<br/>
          <strong>Next:</strong> <em>Pricing</em> shows commercial terms &rarr;
        </p>

        <!-- THE COST TAB THAT WINS APPROVAL -->
        <h3 class="text-sm font-medium text-ink-700 mb-2">The Cost Tab That Wins Budget Approval</h3>
        <div class="bg-gradient-to-r from-blue-50 to-green-50 p-3 text-sm mb-4">
          <ol class="list-decimal list-inside text-ink-600 space-y-1">
            <li><strong>Phase Breakdown</strong> – see where investment goes in each delivery phase</li>
            <li><strong>Fixed vs. Variable</strong> – understand one-time vs. ongoing costs</li>
            <li><strong>Cost Drivers</strong> – transparency on what builds up to total investment</li>
            <li><strong>Optimization Options</strong> – concrete levers if budget is constrained</li>
            <li><strong>ROI Comparison</strong> – justify investment against manual alternative</li>
            <li><strong>Assumptions</strong> – calculation basis for audit trail</li>
          </ol>
          <p class="text-ink-500 mt-2 text-xs">
            Procurement &amp; Finance get full cost transparency; Executives get investment justification.
          </p>
        </div>
      `
    },

    pricing: {
      title: 'Pricing (Fixed-Price Recommendations)',
      html: `
        <h3 class="text-sm font-medium text-ink-700 mb-2">What This Tab Shows</h3>
        <p class="text-ink-600 mb-4">
          Pricing recommendations based on cost analysis, showing different price points
          that balance profitability risk against competitive positioning.
        </p>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Questions This Answers</h3>
        <ul class="list-disc list-inside text-ink-600 mb-4 space-y-1">
          <li>What should we quote for this project?</li>
          <li>What's the minimum viable price?</li>
          <li>What price achieves our target margin?</li>
          <li>What's the optimal risk/reward balance?</li>
        </ul>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Key Metrics Explained</h3>
        <div class="overflow-x-auto mb-4">
          <table class="min-w-full text-sm">
            <thead class="bg-ink-50">
              <tr>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Price Point</th>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Definition</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-ink-100">
              <tr><td class="px-3 py-2 text-ink-700">Minimum Viable</td><td class="px-3 py-2 text-ink-600">Covers P85 cost (break-even)</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Safe Price</td><td class="px-3 py-2 text-ink-600">Max 5% loss probability</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Target Price</td><td class="px-3 py-2 text-ink-600">Achieves 30% target margin</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Optimal Price</td><td class="px-3 py-2 text-ink-600">Best balance of risk and margin</td></tr>
            </tbody>
          </table>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">How to Read the Charts</h3>
        <div class="bg-ink-50 p-3 mb-4 text-sm">
          <p class="mb-2"><strong class="text-ink-700">Price vs Loss Probability:</strong> <span class="text-ink-600">Shows how loss risk decreases as price increases. Green dashed line at 5% is the "safe" threshold.</span></p>
          <p class="mb-2"><strong class="text-ink-700">Margin Analysis:</strong> <span class="text-ink-600">Expected margin at each price tier</span></p>
          <p><strong class="text-ink-700">Discount Sensitivity:</strong> <span class="text-ink-600">How margins change with customer discounts</span></p>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">What to Look For</h3>
        <ul class="list-disc list-inside text-ink-600 mb-4 space-y-1">
          <li><span class="text-green-600">Healthy:</span> Wide gap between minimum and optimal, room to negotiate</li>
          <li><span class="text-amber-600">Caution:</span> Tight margins, limited pricing flexibility</li>
          <li><span class="text-red-600">Risk:</span> Optimal price very close to minimum viable</li>
        </ul>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Talk Track</h3>
        <blockquote class="border-l-2 border-ink-300 pl-4 text-ink-600 italic mb-4">
          "Based on our cost analysis, minimum viable price is [X] EUR (break-even).
          Safe price at 5% loss risk is [Y] EUR. I recommend [Z] EUR as the optimal
          balance of risk and competitive pricing, giving us [W] EUR expected margin."
        </blockquote>

        <h3 class="text-sm font-medium text-ink-700 mb-2">How This Fits the Story</h3>
        <p class="text-ink-600">
          <strong>Previous:</strong> <em>Costs</em> showed our internal costs.<br/>
          <strong>This tab:</strong> Shows what we should charge.<br/>
          <strong>Next:</strong> <em>Scenarios</em> for exploring alternatives &rarr;
        </p>
      `
    },

    scenarios: {
      title: 'Scenarios (What-If Analysis)',
      html: `
        <h3 class="text-sm font-medium text-ink-700 mb-2">What This Tab Shows</h3>
        <p class="text-ink-600 mb-4">
          Interactive parameter exploration allowing you to test alternative scenarios
          and see their impact on duration, cost, and pricing without modifying the
          original analysis.
        </p>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Questions This Answers</h3>
        <ul class="list-disc list-inside text-ink-600 mb-4 space-y-1">
          <li>How does adding developers affect duration and cost?</li>
          <li>What if our labor rate changes?</li>
          <li>How sensitive is the project to pricing assumptions?</li>
          <li>What trade-offs exist between speed and cost?</li>
        </ul>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Adjustable Parameters</h3>
        <div class="overflow-x-auto mb-4">
          <table class="min-w-full text-sm">
            <thead class="bg-ink-50">
              <tr>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Category</th>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Parameters</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-ink-100">
              <tr><td class="px-3 py-2 text-ink-700">Team</td><td class="px-3 py-2 text-ink-600">Developers, Hours/Week, Focus Factor</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Costs</td><td class="px-3 py-2 text-ink-600">Labor Rate, Fixed Monthly Overhead</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Pricing</td><td class="px-3 py-2 text-ink-600">Market Rate, Target Margin, Max Loss Risk</td></tr>
            </tbody>
          </table>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">How to Use</h3>
        <ol class="list-decimal list-inside text-ink-600 mb-4 space-y-1">
          <li>Adjust parameter sliders and inputs</li>
          <li>Click "Calculate Scenario"</li>
          <li>Compare Original vs Scenario results</li>
          <li>Note the delta (change) for each metric</li>
          <li>Reset to try different combinations</li>
        </ol>

        <h3 class="text-sm font-medium text-ink-700 mb-2">What to Look For</h3>
        <ul class="list-disc list-inside text-ink-600 mb-4 space-y-1">
          <li><span class="text-green-600">Opportunity:</span> Small changes with big positive impact</li>
          <li><span class="text-amber-600">Trade-off:</span> Duration vs. cost balance points</li>
          <li><span class="text-red-600">Diminishing Returns:</span> Adding resources with little benefit</li>
        </ul>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Talk Track</h3>
        <blockquote class="border-l-2 border-ink-300 pl-4 text-ink-600 italic mb-4">
          "If we add [X] developer(s), duration drops from [Y] to [Z] days, but cost
          increases from [A] to [B] EUR. The optimal price becomes [C] EUR, a [D] EUR
          difference. Would this trade-off work for your timeline needs?"
        </blockquote>

        <h3 class="text-sm font-medium text-ink-700 mb-2">How This Fits the Story</h3>
        <p class="text-ink-600">
          <strong>Previous:</strong> <em>Pricing</em> gave our recommendations.<br/>
          <strong>This tab:</strong> Lets stakeholders explore alternatives.<br/>
          <strong>End of narrative arc.</strong> Return to Overview for summary.
        </p>
      `
    },

    scope: {
      title: 'Scope - Business Capabilities Guide',
      html: `
        <div class="space-y-5">
          <!-- The Core Narrative -->
          <div class="bg-accent-50 border border-accent-200 p-4">
            <h3 class="text-sm font-semibold text-accent-800 mb-2">The Scope Narrative</h3>
            <blockquote class="text-accent-700 italic">
              "This is what you're getting, this is what comes later, and here's how each capability supports your business goals."
            </blockquote>
          </div>

          <!-- Purpose -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Purpose of This Page</h3>
            <p class="text-ink-600 text-sm">
              The Scope tab provides <strong>business capability visibility</strong>, answering the fundamental
              questions every stakeholder has: "What am I getting?" and "What comes next?" Every element is
              designed to support investment decisions and set clear expectations.
            </p>
          </div>

          <!-- Value Criteria -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">What Stakeholders Care About</h3>
            <div class="overflow-x-auto">
              <table class="min-w-full text-sm">
                <thead class="bg-ink-50">
                  <tr>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Question</th>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Element</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-ink-100">
                  <tr><td class="px-3 py-2 text-ink-700">What's included in the first release?</td><td class="px-3 py-2 text-ink-600">In Scope (MVP) column</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">What comes in future phases?</td><td class="px-3 py-2 text-ink-600">Future Releases column</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">Which capabilities matter most?</td><td class="px-3 py-2 text-ink-600">Business Capabilities ranking</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">How much effort for each feature?</td><td class="px-3 py-2 text-ink-600">Effort days & percentage per feature</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">What exactly does this feature include?</td><td class="px-3 py-2 text-ink-600">Click any feature &rarr; Detail modal</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">What's the MVP vs total split?</td><td class="px-3 py-2 text-ink-600">Summary cards at top</td></tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Two Views -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Two Views: Business vs Technical</h3>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
              <div class="bg-positive-50 border border-positive-200 p-3">
                <p class="font-medium text-positive-800 mb-2">Stakeholder View (Default)</p>
                <ul class="text-positive-700 space-y-1">
                  <li>&bull; MVP vs Future summary cards</li>
                  <li>&bull; In Scope / Out of Scope columns</li>
                  <li>&bull; Business Capabilities ranking (Top 10+)</li>
                  <li>&bull; Click any feature for full breakdown</li>
                </ul>
                <p class="text-positive-600 text-xs mt-2 italic">Best for: Executive presentations, sales meetings</p>
              </div>
              <div class="bg-ink-50 border border-ink-200 p-3">
                <p class="font-medium text-ink-700 mb-2">Developer View (Toggle)</p>
                <ul class="text-ink-600 space-y-1">
                  <li>&bull; Sunburst hierarchy visualization</li>
                  <li>&bull; Feature &rarr; Story &rarr; Task drill-down</li>
                  <li>&bull; MVP vs Non-MVP effort bar</li>
                  <li>&bull; Interactive chart exploration</li>
                </ul>
                <p class="text-ink-500 text-xs mt-2 italic">Best for: Technical discussions, sprint planning</p>
              </div>
            </div>
          </div>

          <!-- Reading Order -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Recommended Reading Order</h3>
            <ol class="text-sm text-ink-600 space-y-3">
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">1</span>
                <div>
                  <strong class="text-ink-700">Summary Cards (MVP vs Future)</strong><br/>
                  <span class="text-ink-500">Start here. Shows the split between MVP capabilities and future phases. Establishes scope boundaries immediately.</span>
                </div>
              </li>
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">2</span>
                <div>
                  <strong class="text-ink-700">In Scope (MVP) Column</strong><br/>
                  <span class="text-ink-500">The green column shows what's committed for the first release. Each feature shows priority, story count, and effort days.</span>
                </div>
              </li>
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">3</span>
                <div>
                  <strong class="text-ink-700">Future Releases Column</strong><br/>
                  <span class="text-ink-500">Shows what's planned for subsequent releases. Helps stakeholders understand the full roadmap beyond MVP.</span>
                </div>
              </li>
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">4</span>
                <div>
                  <strong class="text-ink-700">Business Capabilities Ranking</strong><br/>
                  <span class="text-ink-500">All capabilities ranked by business priority and effort. Shows MoSCoW breakdown (Must/Should/Could) for each.</span>
                </div>
              </li>
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">5</span>
                <div>
                  <strong class="text-ink-700">Feature Detail Modal (Click any feature)</strong><br/>
                  <span class="text-ink-500">Click any feature row to see the full breakdown: stories, tasks, PERT estimates, KPIs, ROI, and acceptance criteria.</span>
                </div>
              </li>
            </ol>
          </div>

          <!-- Feature Modal Details -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Feature Detail Modal</h3>
            <p class="text-ink-600 text-sm mb-3">
              Click any feature to open a detailed slide-out panel showing:
            </p>
            <div class="bg-ink-50 border border-ink-200 p-3 text-sm space-y-2">
              <p><strong class="text-ink-700">Header:</strong> <span class="text-ink-600">Feature name, MVP badge, business priority, value description</span></p>
              <p><strong class="text-ink-700">Summary Stats:</strong> <span class="text-ink-600">Story count, task count, total effort days, % of project</span></p>
              <p><strong class="text-ink-700">Effort by Priority:</strong> <span class="text-ink-600">Must/Should/Could breakdown in days</span></p>
              <p><strong class="text-ink-700">KPIs & ROI:</strong> <span class="text-ink-600">Success metrics and expected return (if defined)</span></p>
              <p><strong class="text-ink-700">Stories & Tasks:</strong> <span class="text-ink-600">Expandable list with PERT estimates, team assignments, dependencies</span></p>
            </div>
          </div>

          <!-- Key Metrics -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Understanding the Metrics</h3>
            <div class="overflow-x-auto">
              <table class="min-w-full text-sm">
                <thead class="bg-ink-50">
                  <tr>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Metric</th>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">What It Means</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-ink-100">
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Business Priority</td>
                    <td class="px-3 py-2 text-ink-600">High/Medium/Low - reflects business value and strategic importance</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">MoSCoW (M/S/C)</td>
                    <td class="px-3 py-2 text-ink-600">Story-level: Must (critical), Should (important), Could (nice-to-have)</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Effort Days</td>
                    <td class="px-3 py-2 text-ink-600">PERT-estimated development effort (weighted average)</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Effort %</td>
                    <td class="px-3 py-2 text-ink-600">Feature's share of total project effort&mdash;shows relative investment</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">PERT (O/M/P)</td>
                    <td class="px-3 py-2 text-ink-600">Optimistic/Most Likely/Pessimistic estimates in days</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">FF/FB Badges</td>
                    <td class="px-3 py-2 text-ink-600">Feed-forwards (dependencies) and Feedbacks (iteration loops)</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Visual Cues -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Visual Status Indicators</h3>
            <div class="grid grid-cols-1 gap-2 text-sm">
              <div class="flex items-center gap-2 p-2 bg-positive-50 border border-positive-200">
                <span class="px-2 py-0.5 bg-positive-100 text-positive-700 text-xs font-medium">MVP</span>
                <span class="text-positive-700">Included in initial release&mdash;committed deliverable</span>
              </div>
              <div class="flex items-center gap-2 p-2 bg-red-50 border border-red-200">
                <span class="px-2 py-0.5 bg-negative-100 text-negative-700 text-xs">High</span>
                <span class="text-red-700">High business priority&mdash;critical for success</span>
              </div>
              <div class="flex items-center gap-2 p-2 bg-amber-50 border border-amber-200">
                <span class="px-2 py-0.5 bg-caution-100 text-caution-700 text-xs">Medium</span>
                <span class="text-amber-700">Medium priority&mdash;important but not blocking</span>
              </div>
              <div class="flex items-center gap-2 p-2 bg-ink-50 border border-ink-200">
                <span class="px-2 py-0.5 bg-ink-100 text-ink-600 text-xs">Low</span>
                <span class="text-ink-600">Lower priority&mdash;nice to have</span>
              </div>
            </div>
          </div>

          <!-- Talk Track -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Stakeholder Talk Track</h3>
            <blockquote class="border-l-4 border-accent-300 bg-accent-50 pl-4 py-3 text-ink-700 italic text-sm">
              "Let me walk you through what's in scope. The MVP includes <strong>[X] capabilities</strong>
              representing <strong>[Y]%</strong> of the total effort&mdash;shown in the green 'In Scope' column.
              <br/><br/>
              Each capability is ranked by business priority. The top-ranked items deliver the most value for
              your investment. Click any feature to see the full breakdown: stories, tasks, estimates, and
              acceptance criteria.
              <br/><br/>
              The remaining <strong>[Z] capabilities</strong> are planned for future releases. This gives you
              a clear roadmap beyond the MVP."
            </blockquote>
          </div>

          <!-- Interactive Elements -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Interactive Elements</h3>
            <ul class="text-sm text-ink-600 space-y-2">
              <li class="flex items-start gap-2">
                <svg class="w-4 h-4 text-accent-500 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 15l-2 5L9 9l11 4-5 2zm0 0l5 5M7.188 2.239l.777 2.897M5.136 7.965l-2.898-.777M13.95 4.05l-2.122 2.122m-5.657 5.656l-2.12 2.122"/>
                </svg>
                <span><strong>Click any feature row</strong> to open detailed breakdown with stories, tasks, estimates, and KPIs</span>
              </li>
              <li class="flex items-start gap-2">
                <svg class="w-4 h-4 text-ink-400 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/>
                </svg>
                <span><strong>Stakeholder/Developer toggle</strong> to switch between business and technical views</span>
              </li>
              <li class="flex items-start gap-2">
                <svg class="w-4 h-4 text-ink-400 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/>
                </svg>
                <span><strong>"Show more capabilities"</strong> to expand the full list beyond top 10</span>
              </li>
              <li class="flex items-start gap-2">
                <svg class="w-4 h-4 text-ink-400 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/>
                </svg>
                <span><strong>Developer view: Sunburst chart</strong> shows Feature &rarr; Story &rarr; Task hierarchy</span>
              </li>
              <li class="flex items-start gap-2">
                <svg class="w-4 h-4 text-ink-400 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/>
                </svg>
                <span><strong>Expand story rows</strong> (in modal) to see individual tasks with PERT estimates</span>
              </li>
            </ul>
          </div>

          <!-- The 6-Element Summary -->
          <div class="bg-ink-50 border border-ink-200 p-4">
            <h3 class="text-sm font-medium text-ink-800 mb-2">The Scope Story in 6 Elements</h3>
            <p class="text-xs text-ink-500 mb-3">If you only have 60 seconds, focus on these:</p>
            <ol class="text-sm text-ink-600 space-y-1">
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">1</span>
                <span>MVP feature count & effort percentage (establishes scope)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">2</span>
                <span>In Scope column (what they're getting first)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">3</span>
                <span>Future Releases column (what comes next)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">4</span>
                <span>Business priority ranking (value prioritization)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">5</span>
                <span>Click-through to feature details (credibility)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-accent-100 text-accent-700 flex items-center justify-center text-xs font-medium">6</span>
                <span>MoSCoW breakdown per feature (priority transparency)</span>
              </li>
            </ol>
          </div>

          <!-- Navigation -->
          <div class="pt-2 border-t border-ink-200">
            <h3 class="text-sm font-medium text-ink-800 mb-2">Dashboard Navigation</h3>
            <p class="text-sm text-ink-600">
              <strong>This tab:</strong> What's being built&mdash;MVP vs future capabilities<br/>
              <strong>Related:</strong> <em>Overview</em> &rarr; Executive summary with delivery timeline<br/>
              <strong>Related:</strong> <em>Timeline</em> &rarr; When each capability gets delivered
            </p>
          </div>
        </div>
      `
    },

    risk: {
      title: 'Risk - Reputational Risk Control Guide',
      html: `
        <div class="space-y-5">
          <!-- The Core Narrative -->
          <div class="bg-amber-50 border border-amber-200 p-4">
            <h3 class="text-sm font-semibold text-amber-800 mb-2">The Risk Narrative</h3>
            <blockquote class="text-amber-700 italic">
              "Reputational risk under control: security, privacy, and answer quality&mdash;tracked with owners and due dates."
            </blockquote>
            <p class="text-amber-600 text-xs mt-2">
              Or: "Where the project could derail due to rework&mdash;and how we're decoupling and locking down uncertainty early."
            </p>
          </div>

          <!-- Purpose -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Purpose of This Page</h3>
            <p class="text-ink-600 text-sm">
              The Risk tab is designed for an <strong>executive/compliance audience</strong>. The goal is to:
            </p>
            <ul class="text-sm text-ink-600 mt-2 space-y-1">
              <li class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-amber-500"></span>
                <span><strong>Reduce reputational fear</strong> (AI hallucinations, citations, errors)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-amber-500"></span>
                <span><strong>Demonstrate operational control</strong> (mitigations, owners, due dates)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-amber-500"></span>
                <span><strong>Make risk actionable</strong> (what must be done, by when)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-amber-500"></span>
                <span><strong>Connect risk to impact</strong> (time/cost/rework)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-amber-500"></span>
                <span><strong>Executive readability</strong> (understood fast)</span>
              </li>
            </ul>
          </div>

          <!-- Value Criteria -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">What Stakeholders Care About</h3>
            <div class="overflow-x-auto">
              <table class="min-w-full text-sm">
                <thead class="bg-ink-50">
                  <tr>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Question</th>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Element</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-ink-100">
                  <tr><td class="px-3 py-2 text-ink-700">What can go wrong and how do you prevent it?</td><td class="px-3 py-2 text-ink-600">Critical Risks Traffic Light + mitigations</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">Is there real governance (not just promises)?</td><td class="px-3 py-2 text-ink-600">RAID Register with probability/impact + owners</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">Is our data handling compliant?</td><td class="px-3 py-2 text-ink-600">Data Privacy (PII) Controls + mitigations</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">How do you prevent the AI from making things up?</td><td class="px-3 py-2 text-ink-600">AI Safety Gate + Go/No-Go criteria</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">When will risks be addressed?</td><td class="px-3 py-2 text-ink-600">Mitigation Roadmap (mini timeline)</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">How are you measuring risk objectively?</td><td class="px-3 py-2 text-ink-600">Quantitative Scorecards + trends</td></tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Prioritized Elements -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Prioritized Risk Elements (Highest &rarr; Lowest Value)</h3>
            <ol class="text-sm text-ink-600 space-y-3">
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-red-100 text-red-700 flex items-center justify-center text-xs font-medium">1</span>
                <div>
                  <strong class="text-ink-700">Critical Risks Traffic Light + Mitigation</strong><br/>
                  <span class="text-ink-500">This is what a compliance firm buys: "what can go wrong and how do you prevent it?" A Top 5&ndash;8 risk list with one-line mitigation creates immediate peace of mind.</span><br/>
                  <span class="text-ink-400 text-xs">Visual: Table or tiles with Risk | Level | Impact | Mitigation | Owner | ETA. Tags: AI / Security / Integration / Operations / Customer</span>
                </div>
              </li>
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-amber-100 text-amber-700 flex items-center justify-center text-xs font-medium">2</span>
                <div>
                  <strong class="text-ink-700">Mini RAID Register</strong><br/>
                  <span class="text-ink-500">The professional, actionable version of the traffic light. Shows real governance (not promises) and includes non-technical risks (access, SMEs, legal, data policy).</span><br/>
                  <span class="text-ink-400 text-xs">Visual: Compact table with filters + counter "Red risks: N"</span>
                </div>
              </li>
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-purple-100 text-purple-700 flex items-center justify-center text-xs font-medium">3</span>
                <div>
                  <strong class="text-ink-700">Data Privacy (PII) + Mitigations</strong><br/>
                  <span class="text-ink-500">In compliance this is as important as hallucinations&mdash;legal, reputational, and viability risk. Showing it clearly boosts credibility across the whole project.</span><br/>
                  <span class="text-ink-400 text-xs">Visual: "Privacy Risk" card + controls checklist (roles, encryption, logging, retention/deletion, data residency)</span>
                </div>
              </li>
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-blue-100 text-blue-700 flex items-center justify-center text-xs font-medium">4</span>
                <div>
                  <strong class="text-ink-700">Hallucination Guardrails + Go/No-Go Criteria</strong><br/>
                  <span class="text-ink-500">The hardest question: "How do you prevent the model from making things up?" Shows validation before go-live, not just "RAG + human."</span><br/>
                  <span class="text-ink-400 text-xs">Visual: "AI Safety Gate" card with % answers with citations, % correct 'not found', human fallback rate, go-live threshold</span>
                </div>
              </li>
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-positive-100 text-positive-700 flex items-center justify-center text-xs font-medium">5</span>
                <div>
                  <strong class="text-ink-700">Mitigation Roadmap</strong><br/>
                  <span class="text-ink-500">Turns fear into a plan: "weeks 1&ndash;2 close uncertainty, 3&ndash;4 decouple, 5+ harden." Also explains why the delivery timeline is what it is.</span><br/>
                  <span class="text-ink-400 text-xs">Visual: Short weekly/phased timeline with 5&ndash;7 milestones</span>
                </div>
              </li>
              <li class="flex gap-3">
                <span class="flex-shrink-0 w-6 h-6 rounded-full bg-ink-100 text-ink-700 flex items-center justify-center text-xs font-medium">6</span>
                <div>
                  <strong class="text-ink-700">Quantitative Risk Scorecards + Trend</strong><br/>
                  <span class="text-ink-500">Adds engineering signal and "measurable validation," but only helps stakeholders when connected to actions/mitigations&mdash;hence after the traffic light/RAID.</span><br/>
                  <span class="text-ink-400 text-xs">Visual: Small cards with &triangle;/&triangledown; trend vs last update</span>
                </div>
              </li>
            </ol>
          </div>

          <!-- Primary vs Drill-down -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Primary View vs Drill-Down (Don't Scare Executives)</h3>
            <div class="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
              <div class="bg-positive-50 border border-positive-200 p-3">
                <p class="font-medium text-positive-800 mb-2">Primary (Always Visible)</p>
                <ul class="text-positive-700 space-y-1">
                  <li>&bull; Traffic light status (overall posture)</li>
                  <li>&bull; Top risks + one-line mitigations</li>
                  <li>&bull; Mini RAID summary</li>
                  <li>&bull; Privacy controls card</li>
                  <li>&bull; AI Safety Gate card</li>
                  <li>&bull; Next mitigation deadline</li>
                </ul>
                <p class="text-positive-600 text-xs mt-2 italic">Show these in the first 10 seconds</p>
              </div>
              <div class="bg-ink-50 border border-ink-200 p-3">
                <p class="font-medium text-ink-700 mb-2">Drill-Down (Optional Expand)</p>
                <ul class="text-ink-600 space-y-1">
                  <li>&bull; Network graph / node map</li>
                  <li>&bull; High-risk tasks list (granular)</li>
                  <li>&bull; Critical cycles + cycle drivers</li>
                  <li>&bull; Historical trend data</li>
                  <li>&bull; % tasks with feedback loops</li>
                </ul>
                <p class="text-ink-500 text-xs mt-2 italic">Good for engineering drill-down, not the hero view</p>
              </div>
            </div>
            <p class="text-xs text-ink-500 mt-2">
              <strong>Why separate?</strong> Network graphs can look like a problem and scare executives. Keep technical details as secondary drill-down with strong defaults/filters.
            </p>
          </div>

          <!-- Risk Severity -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Risk Severity Indicators</h3>
            <div class="grid grid-cols-1 gap-2 text-sm">
              <div class="flex items-center gap-2 p-2 bg-red-50 border border-red-200">
                <span class="w-4 h-4 rounded-full bg-red-500"></span>
                <span class="px-2 py-0.5 bg-red-100 text-red-700 text-xs font-medium">Red / Critical</span>
                <span class="text-red-700">Requires immediate attention&mdash;blocks progress or creates liability</span>
              </div>
              <div class="flex items-center gap-2 p-2 bg-amber-50 border border-amber-200">
                <span class="w-4 h-4 rounded-full bg-amber-500"></span>
                <span class="px-2 py-0.5 bg-amber-100 text-amber-700 text-xs font-medium">Amber / Medium</span>
                <span class="text-amber-700">Active monitoring&mdash;mitigation in progress with deadline</span>
              </div>
              <div class="flex items-center gap-2 p-2 bg-positive-50 border border-positive-200">
                <span class="w-4 h-4 rounded-full bg-positive-500"></span>
                <span class="px-2 py-0.5 bg-positive-100 text-positive-700 text-xs font-medium">Green / Low</span>
                <span class="text-positive-700">Under control&mdash;standard procedures in place</span>
              </div>
            </div>
          </div>

          <!-- AI Safety Gate Detail -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">AI Safety Gate Metrics</h3>
            <p class="text-ink-600 text-sm mb-2">The hardest question executives ask: "How do you prevent the AI from making things up?"</p>
            <div class="bg-blue-50 border border-blue-200 p-3 text-sm">
              <div class="grid grid-cols-2 gap-3">
                <div>
                  <p class="text-blue-800 font-medium">% Answers with Citations</p>
                  <p class="text-blue-600 text-xs">Every answer traceable to source documents</p>
                </div>
                <div>
                  <p class="text-blue-800 font-medium">% Correct 'Not Found'</p>
                  <p class="text-blue-600 text-xs">Model admits uncertainty vs fabricating</p>
                </div>
                <div>
                  <p class="text-blue-800 font-medium">Human Fallback Rate</p>
                  <p class="text-blue-600 text-xs">% escalated to human review</p>
                </div>
                <div>
                  <p class="text-blue-800 font-medium">Go-Live Threshold</p>
                  <p class="text-blue-600 text-xs">Minimum quality gate before production</p>
                </div>
              </div>
              <p class="text-blue-500 text-xs mt-2 italic">If metrics aren't real yet, show "baseline pending" but include the framework and targets.</p>
            </div>
          </div>

          <!-- Key Metrics -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Understanding the Metrics</h3>
            <div class="overflow-x-auto">
              <table class="min-w-full text-sm">
                <thead class="bg-ink-50">
                  <tr>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Metric</th>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">What It Means</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-ink-100">
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Risk Count by Severity</td>
                    <td class="px-3 py-2 text-ink-600">Total risks grouped by Red/Amber/Green</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Mitigation Coverage</td>
                    <td class="px-3 py-2 text-ink-600">% of identified risks with active mitigation plans</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Open Issues</td>
                    <td class="px-3 py-2 text-ink-600">Items requiring stakeholder decisions or external input</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Dependencies</td>
                    <td class="px-3 py-2 text-ink-600">External factors that could impact risk posture</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Next Mitigation Due</td>
                    <td class="px-3 py-2 text-ink-600">Nearest deadline for a risk mitigation action</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Human-in-the-Loop Coverage</td>
                    <td class="px-3 py-2 text-ink-600">% of AI outputs with human validation (quality control)</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Talk Track -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Stakeholder Talk Track</h3>
            <blockquote class="border-l-4 border-amber-300 bg-amber-50 pl-4 py-3 text-ink-700 italic text-sm">
              "Let me show you how we're managing risk. Our overall status is <strong>[GREEN/AMBER/RED]</strong>.
              We've identified <strong>[X] risks</strong>, with <strong>[Y] high-severity</strong> items actively
              being mitigated.
              <br/><br/>
              For data privacy, we have <strong>[controls summary]</strong> in place&mdash;encryption, access controls,
              retention policies. For AI answer quality, we've implemented guardrails requiring <strong>[citation %]</strong>
              of answers to have source citations, with <strong>[fallback %]</strong> escalated to human review.
              <br/><br/>
              The mitigation roadmap shows: weeks 1&ndash;2 we close uncertainty, weeks 3&ndash;4 we decouple dependencies,
              week 5+ we harden. Each risk has an owner and deadline. The next mitigation is due <strong>[DATE]</strong>
              for <strong>[RISK NAME]</strong>."
            </blockquote>
          </div>

          <!-- Interactive Elements -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Interactive Elements</h3>
            <ul class="text-sm text-ink-600 space-y-2">
              <li class="flex items-start gap-2">
                <svg class="w-4 h-4 text-amber-500 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 15l-2 5L9 9l11 4-5 2zm0 0l5 5M7.188 2.239l.777 2.897M5.136 7.965l-2.898-.777M13.95 4.05l-2.122 2.122m-5.657 5.656l-2.12 2.122"/>
                </svg>
                <span><strong>Click any risk row</strong> to see full details: description, impact, mitigation plan, owner, and timeline</span>
              </li>
              <li class="flex items-start gap-2">
                <svg class="w-4 h-4 text-ink-400 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/>
                </svg>
                <span><strong>Expand RAID sections</strong> to view Assumptions, Issues, and Dependencies separately</span>
              </li>
              <li class="flex items-start gap-2">
                <svg class="w-4 h-4 text-ink-400 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/>
                </svg>
                <span><strong>Switch to Developer view</strong> for network graph and technical risk analysis</span>
              </li>
              <li class="flex items-start gap-2">
                <svg class="w-4 h-4 text-ink-400 mt-0.5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 7l5 5m0 0l-5 5m5-5H6"/>
                </svg>
                <span><strong>View mitigation timeline</strong> to see phased risk reduction plan</span>
              </li>
            </ul>
          </div>

          <!-- The 6-Element Summary -->
          <div class="bg-ink-50 border border-ink-200 p-4">
            <h3 class="text-sm font-medium text-ink-800 mb-2">The Risk Tab That Wins Trust (6 Elements)</h3>
            <p class="text-xs text-ink-500 mb-3">If you can only show 6 things to win executive confidence:</p>
            <ol class="text-sm text-ink-600 space-y-1">
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-red-100 text-red-700 flex items-center justify-center text-xs font-medium">1</span>
                <span>Top risks traffic light + one-line mitigation (with owners)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-amber-100 text-amber-700 flex items-center justify-center text-xs font-medium">2</span>
                <span>Mini RAID register (prob/impact + triggers)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-purple-100 text-purple-700 flex items-center justify-center text-xs font-medium">3</span>
                <span>Privacy/PII controls (card)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-blue-100 text-blue-700 flex items-center justify-center text-xs font-medium">4</span>
                <span>AI hallucination guardrails + Go/No-Go criteria (card)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-positive-100 text-positive-700 flex items-center justify-center text-xs font-medium">5</span>
                <span>Mitigation roadmap (mini timeline)</span>
              </li>
              <li class="flex items-center gap-2">
                <span class="w-5 h-5 rounded bg-ink-100 text-ink-700 flex items-center justify-center text-xs font-medium">6</span>
                <span>Quant scorecards + trend (supporting evidence)</span>
              </li>
            </ol>
            <p class="text-xs text-ink-500 mt-3 border-t border-ink-200 pt-2">
              <strong>Drill-down (optional):</strong> Network graph + high-risk tasks list
            </p>
          </div>

          <!-- Navigation -->
          <div class="pt-2 border-t border-ink-200">
            <h3 class="text-sm font-medium text-ink-800 mb-2">Dashboard Navigation</h3>
            <p class="text-sm text-ink-600">
              <strong>This tab:</strong> What could go wrong and how we're managing it<br/>
              <strong>Previous:</strong> <em>Scope</em> &rarr; What we're building<br/>
              <strong>Related:</strong> <em>Overview</em> &rarr; Shows #1 risk in the hero banner<br/>
              <strong>Next:</strong> <em>Team</em> &rarr; Who is doing the work
            </p>
          </div>
        </div>
      `
    },

    team: {
      title: 'Team - Resource & Capacity Guide',
      html: `
        <div class="space-y-5">
          <!-- The Core Narrative -->
          <div class="bg-accent-50 border border-accent-200 p-4">
            <h3 class="text-sm font-semibold text-accent-800 mb-2">The Team Narrative</h3>
            <blockquote class="text-accent-700 italic">
              "Here's who is working on this, how much capacity we have, and how the work is distributed across the team."
            </blockquote>
          </div>

          <!-- Purpose -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Purpose of This Page</h3>
            <p class="text-ink-600 text-sm">
              The Team tab provides <strong>resource and capacity visibility</strong>, showing stakeholders
              the team composition, workload distribution, and capacity utilization for the project.
            </p>
          </div>

          <!-- Questions Answered -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Questions This Answers</h3>
            <div class="overflow-x-auto">
              <table class="min-w-full text-sm">
                <thead class="bg-ink-50">
                  <tr>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Question</th>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Element</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-ink-100">
                  <tr><td class="px-3 py-2 text-ink-700">Who is on the team?</td><td class="px-3 py-2 text-ink-600">Team composition summary</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">How much capacity do we have?</td><td class="px-3 py-2 text-ink-600">Weekly capacity metrics</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">How is work distributed?</td><td class="px-3 py-2 text-ink-600">Workload charts by team/person</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">Are we over/under capacity?</td><td class="px-3 py-2 text-ink-600">Utilization indicators</td></tr>
                  <tr><td class="px-3 py-2 text-ink-700">What's the task breakdown?</td><td class="px-3 py-2 text-ink-600">Task distribution by status/priority</td></tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Key Metrics -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Understanding the Metrics</h3>
            <div class="overflow-x-auto">
              <table class="min-w-full text-sm">
                <thead class="bg-ink-50">
                  <tr>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Metric</th>
                    <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">What It Means</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-ink-100">
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Team Size</td>
                    <td class="px-3 py-2 text-ink-600">Number of developers allocated to the project</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Hours/Week/Dev</td>
                    <td class="px-3 py-2 text-ink-600">Weekly hours each developer can commit</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Focus Factor</td>
                    <td class="px-3 py-2 text-ink-600">Percentage of time on productive work (vs meetings, etc.)</td>
                  </tr>
                  <tr>
                    <td class="px-3 py-2 text-ink-700 font-medium">Effective Capacity</td>
                    <td class="px-3 py-2 text-ink-600">Team Size × Hours × Focus Factor = actual productive hours</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Talk Track -->
          <div>
            <h3 class="text-sm font-medium text-ink-800 mb-2">Stakeholder Talk Track</h3>
            <blockquote class="border-l-4 border-accent-300 bg-accent-50 pl-4 py-3 text-ink-700 italic text-sm">
              "The team consists of <strong>[X] developers</strong> with <strong>[Y] effective hours</strong>
              per week. The workload distribution shows <strong>[ASSESSMENT]</strong>. Based on current
              capacity, we're tracking to deliver within the timeline estimates."
            </blockquote>
          </div>

          <!-- Navigation -->
          <div class="pt-2 border-t border-ink-200">
            <h3 class="text-sm font-medium text-ink-800 mb-2">Dashboard Navigation</h3>
            <p class="text-sm text-ink-600">
              <strong>This tab:</strong> Who is doing the work and capacity analysis<br/>
              <strong>Previous:</strong> <em>Risk</em> &rarr; What could go wrong<br/>
              <strong>Next:</strong> <em>Timeline</em> &rarr; When things get delivered
            </p>
          </div>
        </div>
      `
    }
  },

  /**
   * Open the info modal for a specific tab
   * @param {string} tabId - The tab identifier (e.g., 'overview', 'structure')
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
      <div class="bg-white border border-ink-200 w-[85vw] max-w-6xl max-h-[85vh] flex flex-col">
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
        // Support both tab systems: .tab-btn (index.html) and .dashboard-tab (dashboard_nav.html)
        const activeTab = document.querySelector('.tab-btn.border-ink-800') ||
                          document.querySelector('.dashboard-tab.border-ink-800');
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

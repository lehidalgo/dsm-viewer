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
      title: 'Costs (Internal Cost Analysis)',
      html: `
        <h3 class="text-sm font-medium text-ink-700 mb-2">What This Tab Shows</h3>
        <p class="text-ink-600 mb-4">
          Monte Carlo simulation results for internal delivery costs, showing the probability
          distribution and breakdown of cost components.
        </p>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Questions This Answers</h3>
        <ul class="list-disc list-inside text-ink-600 mb-4 space-y-1">
          <li>What will it cost us to deliver this project?</li>
          <li>What's the split between labor and fixed costs?</li>
          <li>What discount levels are financially safe?</li>
          <li>What's our cost at different confidence levels?</li>
        </ul>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Key Metrics Explained</h3>
        <div class="overflow-x-auto mb-4">
          <table class="min-w-full text-sm">
            <thead class="bg-ink-50">
              <tr>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Metric</th>
                <th class="px-3 py-2 text-left text-xs font-medium text-ink-500 uppercase">Meaning</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-ink-100">
              <tr><td class="px-3 py-2 text-ink-700">Cost P50</td><td class="px-3 py-2 text-ink-600">Expected cost (aggressive target)</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Cost P85</td><td class="px-3 py-2 text-ink-600">Commitment baseline (85% confidence)</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Cost P95</td><td class="px-3 py-2 text-ink-600">Worst-case budget (contingency)</td></tr>
              <tr><td class="px-3 py-2 text-ink-700">Max Safe Discount</td><td class="px-3 py-2 text-ink-600">Highest discount maintaining profitability</td></tr>
            </tbody>
          </table>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">How to Read the Charts</h3>
        <div class="bg-ink-50 p-3 mb-4 text-sm">
          <p class="mb-2"><strong class="text-ink-700">Cost Distribution:</strong> <span class="text-ink-600">Histogram showing frequency of cost outcomes from 10,000 simulations</span></p>
          <p class="mb-2"><strong class="text-ink-700">Break-Even Chart:</strong> <span class="text-ink-600">Shows profit probability at different price points</span></p>
          <p><strong class="text-ink-700">Discount Viability Table:</strong> <span class="text-ink-600">Margin and risk at each discount tier</span></p>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Cost Calculation</h3>
        <div class="bg-ink-50 p-3 mb-4 text-sm font-mono text-xs">
          <p>Labor Cost = Duration (hours) &times; Labor Rate</p>
          <p>Fixed Cost = Duration (months) &times; Fixed Monthly</p>
          <p>Total Cost = Labor Cost + Fixed Cost</p>
        </div>

        <h3 class="text-sm font-medium text-ink-700 mb-2">What to Look For</h3>
        <ul class="list-disc list-inside text-ink-600 mb-4 space-y-1">
          <li><span class="text-green-600">Healthy:</span> Narrow distribution, good margins at target discount</li>
          <li><span class="text-amber-600">Caution:</span> Wide distribution, thin margins</li>
          <li><span class="text-red-600">Risk:</span> Long tail to the right, discount erodes all margin</li>
        </ul>

        <h3 class="text-sm font-medium text-ink-700 mb-2">Talk Track</h3>
        <blockquote class="border-l-2 border-ink-300 pl-4 text-ink-600 italic mb-4">
          "Running 10,000 Monte Carlo simulations, we estimate [X] EUR internal cost at
          P85 confidence. This breaks down into labor costs and fixed overhead. The cost
          distribution shows the range of possible outcomes. We can safely offer up to
          [Y]% discount while maintaining profitability."
        </blockquote>

        <h3 class="text-sm font-medium text-ink-700 mb-2">How This Fits the Story</h3>
        <p class="text-ink-600">
          <strong>Previous:</strong> <em>Timeline</em> showed structure and schedule.<br/>
          <strong>This tab:</strong> Shows what it will cost internally.<br/>
          <strong>Next:</strong> <em>Pricing</em> shows what to charge &rarr;
        </p>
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

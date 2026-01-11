/**
 * AppState - Unified State Management for DSM Viewer
 *
 * Single source of truth for all application state.
 * Implements observer pattern for reactive updates.
 *
 * @module store
 */

/**
 * Generate UUID v4
 * @returns {string}
 */
function generateId() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
        const r = Math.random() * 16 | 0;
        const v = c === 'x' ? r : (r & 0x3 | 0x8);
        return v.toString(16);
    });
}

/**
 * Format number with locale-specific formatting
 * @param {number} n - Number to format
 * @param {number} decimals - Maximum decimal places
 * @returns {string}
 */
function formatNumber(n, decimals = 0) {
    if (typeof n !== 'number' || isNaN(n)) return 'N/A';
    return n.toLocaleString(undefined, { maximumFractionDigits: decimals });
}

/**
 * Simulation data structure
 * @typedef {Object} Simulation
 * @property {string} id - Unique identifier
 * @property {string} label - User-defined name
 * @property {string} createdAt - ISO 8601 timestamp
 * @property {string} executionPath - Source execution path
 * @property {string} slotConfig - Slot configuration used
 * @property {Object} params - Input parameters
 * @property {Object} results - Calculation results
 * @property {string} [notes] - User notes
 * @property {string[]} [tags] - Tags for organization
 * @property {boolean} [isPinned] - Pinned status
 */

/**
 * AppState class - centralized state management
 */
class AppState {
    constructor() {
        /** @private */
        this._state = {
            // Selection state
            project: null,
            execution: null,
            slot: '',
            discount: '0',

            // Available options
            availableSlots: [],
            availableDiscounts: [],

            // Data state
            originalData: null,
            whatIfData: null,
            whatIfParams: null,
            whatIfPricing: null,
            activeDataMode: 'original', // 'original' | 'whatif'

            // Simulations
            simulations: [],
            activeSimulationId: null,

            // UI state
            activeTab: 'overview',
            sidebarCollapsed: false,
            isCalculating: false,
            lastError: null,
        };

        /** @private */
        this._listeners = new Set();

        /** @private */
        this._abortController = null;

        // Load simulations from localStorage
        this._loadSimulationsFromStorage();
    }

    // ========== Getters ==========

    /**
     * Get current state snapshot (readonly)
     * @returns {Object}
     */
    get state() {
        return { ...this._state };
    }

    /**
     * Get active data based on current mode
     * @returns {Object|null}
     */
    get activeData() {
        return this._state.activeDataMode === 'whatif' && this._state.whatIfData
            ? this._state.whatIfData
            : this._state.originalData;
    }

    /**
     * Get active parameters
     * @returns {Object|null}
     */
    get activeParams() {
        return this._state.activeDataMode === 'whatif' && this._state.whatIfParams
            ? this._state.whatIfParams
            : null;
    }

    /**
     * Get active pricing data
     * @returns {Object|null}
     */
    get activePricing() {
        return this._state.activeDataMode === 'whatif' && this._state.whatIfPricing
            ? this._state.whatIfPricing
            : null;
    }

    /**
     * Check if in what-if mode
     * @returns {boolean}
     */
    get isWhatIfMode() {
        return this._state.activeDataMode === 'whatif' && this._state.whatIfData !== null;
    }

    /**
     * Get active simulation
     * @returns {Simulation|null}
     */
    get activeSimulation() {
        if (!this._state.activeSimulationId) return null;
        return this._state.simulations.find(s => s.id === this._state.activeSimulationId) || null;
    }

    // ========== Subscription ==========

    /**
     * Subscribe to state changes
     * @param {Function} listener - Callback function receiving new state
     * @returns {Function} Unsubscribe function
     */
    subscribe(listener) {
        this._listeners.add(listener);
        return () => this._listeners.delete(listener);
    }

    /**
     * Notify all listeners of state change
     * @private
     */
    _notify() {
        const state = this.state;
        this._listeners.forEach(fn => {
            try {
                fn(state);
            } catch (error) {
                console.error('State listener error:', error);
            }
        });
    }

    // ========== Selection Actions ==========

    /**
     * Set current project
     * @param {string|null} project
     */
    setProject(project) {
        this._state.project = project;
        this._state.execution = null;
        this._state.slot = '';
        this._state.discount = '0';
        this._clearWhatIfData();
        this._notify();
    }

    /**
     * Set current execution
     * @param {string|null} execution
     */
    setExecution(execution) {
        this._state.execution = execution;
        this._state.slot = '';
        this._state.discount = '0';
        this._clearWhatIfData();
        this._notify();
    }

    /**
     * Set current slot
     * @param {string} slot
     */
    setSlot(slot) {
        this._state.slot = slot;
        this._notify();
    }

    /**
     * Set current discount
     * @param {string} discount
     */
    setDiscount(discount) {
        this._state.discount = discount;
        this._notify();
    }

    /**
     * Set available slots
     * @param {string[]} slots
     */
    setAvailableSlots(slots) {
        this._state.availableSlots = slots;
        this._notify();
    }

    /**
     * Set available discounts
     * @param {number[]} discounts
     */
    setAvailableDiscounts(discounts) {
        this._state.availableDiscounts = discounts;
        this._notify();
    }

    // ========== Data Actions ==========

    /**
     * Set original data from server
     * @param {Object} data
     */
    setOriginalData(data) {
        this._state.originalData = data;
        if (this._state.activeDataMode === 'original') {
            this._notify();
        }
    }

    /**
     * Apply what-if calculation results
     * @param {Object} result - API response with original, whatif, pricing
     * @param {Object} params - Input parameters used
     */
    applyWhatIfResult(result, params) {
        this._state.whatIfData = result.whatif;
        this._state.whatIfParams = params;
        this._state.whatIfPricing = result.whatif_pricing;
        this._state.activeDataMode = 'whatif';
        this._state.activeSimulationId = null; // Clear active simulation
        this._notify();
    }

    /**
     * Reset to original data mode
     */
    resetToOriginal() {
        this._clearWhatIfData();
        this._state.activeSimulationId = null;
        this._notify();
    }

    /**
     * Clear what-if data
     * @private
     */
    _clearWhatIfData() {
        this._state.whatIfData = null;
        this._state.whatIfParams = null;
        this._state.whatIfPricing = null;
        this._state.activeDataMode = 'original';
    }

    // ========== UI Actions ==========

    /**
     * Set active tab
     * @param {string} tab
     */
    setActiveTab(tab) {
        this._state.activeTab = tab;
        this._notify();
    }

    /**
     * Toggle sidebar collapsed state
     */
    toggleSidebar() {
        this._state.sidebarCollapsed = !this._state.sidebarCollapsed;
        this._notify();
    }

    /**
     * Set sidebar collapsed state
     * @param {boolean} collapsed
     */
    setSidebarCollapsed(collapsed) {
        this._state.sidebarCollapsed = collapsed;
        this._notify();
    }

    /**
     * Set calculating state
     * @param {boolean} isCalculating
     */
    setCalculating(isCalculating) {
        this._state.isCalculating = isCalculating;
        this._notify();
    }

    /**
     * Set error state
     * @param {string|null} error
     */
    setError(error) {
        this._state.lastError = error;
        this._notify();
    }

    // ========== Simulation Actions ==========

    /**
     * Create a new simulation from current what-if state
     * @param {string} label - User-defined name
     * @param {string} [notes] - Optional notes
     * @returns {Simulation|null} Created simulation or null if not in what-if mode
     */
    createSimulation(label, notes = '') {
        if (!this._state.whatIfData || !this._state.whatIfParams) {
            console.error('Cannot create simulation: no what-if data');
            return null;
        }

        const simulation = {
            id: generateId(),
            label: label,
            createdAt: new Date().toISOString(),
            executionPath: this._state.execution,
            slotConfig: this._state.slot || '1',
            params: { ...this._state.whatIfParams },
            results: {
                whatif: { ...this._state.whatIfData },
                pricing: this._state.whatIfPricing ? { ...this._state.whatIfPricing } : null,
            },
            notes: notes,
            tags: [],
            isPinned: false,
        };

        this._state.simulations.push(simulation);
        this._state.activeSimulationId = simulation.id;
        this._saveSimulationsToStorage();
        this._notify();

        return simulation;
    }

    /**
     * Load a simulation (apply its data)
     * @param {string} simulationId
     * @returns {boolean} Success
     */
    loadSimulation(simulationId) {
        const simulation = this._state.simulations.find(s => s.id === simulationId);
        if (!simulation) {
            console.error('Simulation not found:', simulationId);
            return false;
        }

        // Verify execution matches
        if (simulation.executionPath !== this._state.execution) {
            console.warn('Loading simulation from different execution');
        }

        this._state.whatIfData = simulation.results.whatif;
        this._state.whatIfParams = simulation.params;
        this._state.whatIfPricing = simulation.results.pricing;
        this._state.activeDataMode = 'whatif';
        this._state.activeSimulationId = simulationId;
        this._notify();

        return true;
    }

    /**
     * Delete a simulation
     * @param {string} simulationId
     */
    deleteSimulation(simulationId) {
        const index = this._state.simulations.findIndex(s => s.id === simulationId);
        if (index !== -1) {
            this._state.simulations.splice(index, 1);

            if (this._state.activeSimulationId === simulationId) {
                this._state.activeSimulationId = null;
            }

            this._saveSimulationsToStorage();
            this._notify();
        }
    }

    /**
     * Update simulation metadata
     * @param {string} simulationId
     * @param {Object} updates - Partial updates (label, notes, tags, isPinned)
     */
    updateSimulation(simulationId, updates) {
        const simulation = this._state.simulations.find(s => s.id === simulationId);
        if (simulation) {
            if (updates.label !== undefined) simulation.label = updates.label;
            if (updates.notes !== undefined) simulation.notes = updates.notes;
            if (updates.tags !== undefined) simulation.tags = updates.tags;
            if (updates.isPinned !== undefined) simulation.isPinned = updates.isPinned;

            this._saveSimulationsToStorage();
            this._notify();
        }
    }

    /**
     * Get simulations for current execution
     * @returns {Simulation[]}
     */
    getSimulationsForCurrentExecution() {
        return this._state.simulations.filter(s => s.executionPath === this._state.execution);
    }

    /**
     * Export simulation as JSON
     * @param {string} simulationId
     * @returns {string} JSON string
     */
    exportSimulation(simulationId) {
        const simulation = this._state.simulations.find(s => s.id === simulationId);
        if (!simulation) return null;
        return JSON.stringify(simulation, null, 2);
    }

    /**
     * Import simulation from JSON
     * @param {string} jsonString
     * @returns {Simulation|null}
     */
    importSimulation(jsonString) {
        try {
            const simulation = JSON.parse(jsonString);

            // Validate required fields
            if (!simulation.params || !simulation.results) {
                console.error('Invalid simulation format');
                return null;
            }

            // Generate new ID to avoid conflicts
            simulation.id = generateId();
            simulation.createdAt = new Date().toISOString();

            this._state.simulations.push(simulation);
            this._saveSimulationsToStorage();
            this._notify();

            return simulation;
        } catch (error) {
            console.error('Failed to import simulation:', error);
            return null;
        }
    }

    // ========== Storage ==========

    /**
     * Save simulations to localStorage
     * @private
     */
    _saveSimulationsToStorage() {
        try {
            localStorage.setItem('dsm-viewer-simulations', JSON.stringify(this._state.simulations));
        } catch (error) {
            console.error('Failed to save simulations:', error);
        }
    }

    /**
     * Load simulations from localStorage
     * @private
     */
    _loadSimulationsFromStorage() {
        try {
            const stored = localStorage.getItem('dsm-viewer-simulations');
            if (stored) {
                this._state.simulations = JSON.parse(stored);
            }
        } catch (error) {
            console.error('Failed to load simulations:', error);
            this._state.simulations = [];
        }
    }

    // ========== API Actions ==========

    /**
     * Calculate what-if scenario
     * @param {Object} params - Parameters for calculation
     * @returns {Promise<Object>} API response
     */
    async calculateWhatIf(params) {
        // Cancel any pending request
        if (this._abortController) {
            this._abortController.abort();
        }
        this._abortController = new AbortController();

        this.setCalculating(true);
        this.setError(null);

        try {
            const response = await fetch('/api/whatif/calculate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                signal: this._abortController.signal,
                body: JSON.stringify({
                    execution_path: this._state.execution,
                    slot_config: this._state.slot || '1',
                    discount_pct: parseFloat(this._state.discount) || 0,
                    team: {
                        devs: params.devs,
                        hours_per_week_per_dev: params.hours_per_week_per_dev,
                        focus_factor: params.focus_factor,
                    },
                    costs: {
                        labor_rate_per_hour: params.labor_rate_per_hour,
                        fixed_monthly: params.fixed_monthly,
                    },
                    pricing: {
                        market_rate: params.market_rate,
                        target_margin: params.target_margin || 0.30,
                        max_loss_risk: params.max_loss_risk || 0.05,
                    },
                }),
            });

            if (!response.ok) {
                throw new Error(`Calculation failed: ${response.status}`);
            }

            const result = await response.json();
            this.applyWhatIfResult(result, params);
            return result;

        } catch (error) {
            if (error.name === 'AbortError') {
                console.log('Request cancelled');
                return null;
            }
            this.setError(error.message);
            throw error;

        } finally {
            this.setCalculating(false);
            this._abortController = null;
        }
    }

    // ========== URL State ==========

    /**
     * Get URL search params representing current state
     * @returns {URLSearchParams}
     */
    getUrlParams() {
        const params = new URLSearchParams();
        if (this._state.project) params.set('project', this._state.project);
        if (this._state.execution) params.set('execution', this._state.execution);
        if (this._state.activeTab && this._state.activeTab !== 'overview') {
            params.set('tab', this._state.activeTab);
        }
        if (this._state.slot) params.set('slot', this._state.slot);
        if (this._state.discount && this._state.discount !== '0') {
            params.set('discount', this._state.discount);
        }
        return params;
    }

    /**
     * Restore state from URL params
     * @param {URLSearchParams} params
     */
    restoreFromUrlParams(params) {
        const project = params.get('project');
        const execution = params.get('execution');
        const tab = params.get('tab') || 'overview';
        const slot = params.get('slot') || '';
        const discount = params.get('discount') || '0';

        this._state.project = project;
        this._state.execution = execution;
        this._state.activeTab = tab;
        this._state.slot = slot;
        this._state.discount = discount;
        // Don't notify yet - let the caller handle initialization
    }

    /**
     * Update browser URL with current state
     */
    updateUrl() {
        const params = this.getUrlParams();
        const newUrl = params.toString()
            ? `?${params.toString()}`
            : window.location.pathname;
        history.replaceState(this.state, '', newUrl);
    }
}

// ========== Hydration Helpers ==========

/**
 * Hydrate DOM elements with data from store
 * @param {Object} data - Data object with whatif results
 * @param {Object} params - Parameters used for calculation
 * @param {Object} [pricing] - Pricing data
 * @param {string} discount - Current discount percentage
 */
function hydrateContent(data, params, pricing, discount) {
    if (!data) return;

    const discountNum = parseInt(discount) || 0;
    const effectiveRate = (params?.market_rate || 67) * (1 - discountNum / 100);
    const durationDays = data.duration_p85 || 0;
    const hours = durationDays * 8;
    const revenue = hours * effectiveRate;
    const margin = revenue - (data.cost_p85 || 0);
    const marginPct = revenue > 0 ? (margin / revenue) * 100 : 0;

    // Cost components
    const laborCost = hours * (params?.labor_rate_per_hour || 10);
    const months = durationDays / 30;
    const fixedCost = months * (params?.fixed_monthly || 700);

    // Hydrate all elements with data-field attributes
    const fieldMappings = {
        // Overview/Cost values
        'internal-cost': `${formatNumber(data.cost_p85)} EUR`,
        'total-hours': `${formatNumber(hours)} h`,
        'effective-rate': `${formatNumber(effectiveRate, 2)} EUR/h`,
        'revenue': `${formatNumber(revenue)} EUR`,
        'margin': `${formatNumber(margin)} EUR`,
        'margin-pct': `${formatNumber(marginPct, 1)}%`,
        'break-even-rate': `${formatNumber(data.break_even_rate_p85, 2)} EUR/hr`,
        'max-safe-discount': `${formatNumber(data.max_safe_discount, 0)}%`,

        // Cost breakdown
        'labor-cost': `${formatNumber(laborCost)} EUR`,
        'fixed-cost': `${formatNumber(fixedCost)} EUR`,
        'total-cost': `${formatNumber(data.cost_p85)} EUR`,

        // Config display
        'config-labor-rate': `${formatNumber(params?.labor_rate_per_hour, 2)} €/h`,
        'config-fixed-monthly': `${formatNumber(params?.fixed_monthly)} €`,
        'config-focus-factor': `${Math.round((params?.focus_factor || 0.65) * 100)}%`,
        'config-team-size': `${params?.devs || 3} devs`,
        'config-market-rate': `${formatNumber(params?.market_rate)} EUR/h`,

        // Formulas
        'labor-formula': `(${formatNumber(hours)}h × ${params?.labor_rate_per_hour || 10}€)`,
        'fixed-formula': `(${formatNumber(months, 1)}mo × ${params?.fixed_monthly || 700}€)`,

        // Pricing tab
        'pricing-effective-rate': `${formatNumber(effectiveRate, 2)} EUR/h`,
        'pricing-revenue': `${formatNumber(revenue)} EUR`,
        'pricing-margin': `${formatNumber(margin)} EUR`,

        // Costs tab (stakeholder view)
        'costs-effective-rate': `${formatNumber(effectiveRate, 1)} EUR/h`,
        'costs-labor': `${formatNumber(laborCost)} EUR`,
        'costs-fixed': `${formatNumber(fixedCost)} EUR`,
    };

    // Add pricing values if available
    if (pricing) {
        fieldMappings['price-minimum'] = `${formatNumber(pricing.minimum_viable)} EUR`;
        fieldMappings['price-safe'] = `${formatNumber(pricing.safe_price)} EUR`;
        fieldMappings['price-target'] = `${formatNumber(pricing.target_price)} EUR`;
        fieldMappings['price-optimal'] = `${formatNumber(pricing.optimal_price)} EUR`;
    }

    // Apply all mappings
    Object.entries(fieldMappings).forEach(([field, value]) => {
        document.querySelectorAll(`[data-field="${field}"]`).forEach(el => {
            el.textContent = value;
        });
    });

    // Remove skeleton states
    document.querySelectorAll('[data-skeleton]').forEach(el => {
        el.classList.remove('animate-pulse', 'bg-gray-200');
    });
}

/**
 * Show loading skeletons on data fields
 */
function showSkeletons() {
    document.querySelectorAll('[data-field]').forEach(el => {
        el.classList.add('animate-pulse', 'bg-gray-200', 'rounded');
        el.textContent = '';
    });
}

// ========== Exports ==========

// Create singleton instance
const appState = new AppState();

// Export for ES modules and global access
if (typeof module !== 'undefined' && module.exports) {
    module.exports = { AppState, appState, hydrateContent, showSkeletons, formatNumber };
} else {
    window.AppState = AppState;
    window.appState = appState;
    window.hydrateContent = hydrateContent;
    window.showSkeletons = showSkeletons;
    window.formatNumber = formatNumber;
}

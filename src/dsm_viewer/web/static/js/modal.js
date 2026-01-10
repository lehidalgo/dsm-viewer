/**
 * Modal System for DSM Viewer
 * Provides slide-out detail panels for decisions, dependencies, and other drill-down content
 */

const ModalSystem = {
    container: null,
    backdrop: null,
    content: null,
    isOpen: false,

    /**
     * Initialize the modal system - call once on page load
     */
    init() {
        // Create modal container if it doesn't exist
        if (!document.getElementById('modal-container')) {
            const modalHTML = `
                <div id="modal-container" class="fixed inset-0 z-50 hidden">
                    <!-- Backdrop -->
                    <div id="modal-backdrop"
                         class="absolute inset-0 bg-ink-900/50 transition-opacity duration-300 opacity-0"
                         onclick="ModalSystem.close()"></div>
                    <!-- Panel -->
                    <div id="modal-panel"
                         class="absolute right-0 top-0 h-full w-full max-w-2xl bg-white shadow-2xl transform translate-x-full transition-transform duration-300 ease-out flex flex-col">
                        <!-- Header -->
                        <div id="modal-header" class="flex items-center justify-between px-6 py-4 border-b border-ink-200 bg-ink-50">
                            <h2 id="modal-title" class="text-lg font-medium text-ink-800"></h2>
                            <button onclick="ModalSystem.close()"
                                    class="p-2 text-ink-400 hover:text-ink-600 hover:bg-ink-100 rounded-full transition-colors">
                                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
                                </svg>
                            </button>
                        </div>
                        <!-- Content (scrollable) -->
                        <div id="modal-content" class="flex-1 overflow-y-auto p-6">
                            <!-- Content loaded here -->
                        </div>
                    </div>
                </div>
            `;
            document.body.insertAdjacentHTML('beforeend', modalHTML);
        }

        this.container = document.getElementById('modal-container');
        this.backdrop = document.getElementById('modal-backdrop');
        this.panel = document.getElementById('modal-panel');
        this.content = document.getElementById('modal-content');
        this.titleEl = document.getElementById('modal-title');

        // Close on escape key
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.isOpen) {
                this.close();
            }
        });
    },

    /**
     * Open modal with given title and content
     */
    open(title, contentHTML) {
        if (!this.container) this.init();

        this.titleEl.textContent = title;
        this.content.innerHTML = contentHTML;

        // Show container
        this.container.classList.remove('hidden');

        // Trigger animation (next frame)
        requestAnimationFrame(() => {
            this.backdrop.classList.remove('opacity-0');
            this.backdrop.classList.add('opacity-100');
            this.panel.classList.remove('translate-x-full');
            this.panel.classList.add('translate-x-0');
        });

        this.isOpen = true;
        document.body.classList.add('overflow-hidden');
    },

    /**
     * Close the modal
     */
    close() {
        if (!this.isOpen) return;

        // Trigger close animation
        this.backdrop.classList.remove('opacity-100');
        this.backdrop.classList.add('opacity-0');
        this.panel.classList.remove('translate-x-0');
        this.panel.classList.add('translate-x-full');

        // Hide after animation
        setTimeout(() => {
            this.container.classList.add('hidden');
            this.content.innerHTML = '';
        }, 300);

        this.isOpen = false;
        document.body.classList.remove('overflow-hidden');
    },

    /**
     * Open modal via HTMX - fetches content from URL
     */
    async openFromUrl(title, url) {
        if (!this.container) this.init();

        this.titleEl.textContent = title;
        this.content.innerHTML = `
            <div class="flex items-center justify-center py-12">
                <svg class="animate-spin h-8 w-8 text-ink-400" viewBox="0 0 24 24">
                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none"></circle>
                    <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
            </div>
        `;

        // Show container with loading state
        this.container.classList.remove('hidden');
        requestAnimationFrame(() => {
            this.backdrop.classList.remove('opacity-0');
            this.backdrop.classList.add('opacity-100');
            this.panel.classList.remove('translate-x-full');
            this.panel.classList.add('translate-x-0');
        });

        this.isOpen = true;
        document.body.classList.add('overflow-hidden');

        // Fetch content
        try {
            const response = await fetch(url);
            const html = await response.text();
            this.content.innerHTML = html;
        } catch (error) {
            this.content.innerHTML = `
                <div class="text-center py-12 text-ink-500">
                    <p>Failed to load content</p>
                    <p class="text-sm mt-2">${error.message}</p>
                </div>
            `;
        }
    }
};

/**
 * Expandable item functionality for modal content
 */
function toggleExpandItem(itemId) {
    const details = document.getElementById(`item-details-${itemId}`);
    const icon = document.getElementById(`item-icon-${itemId}`);

    if (details.classList.contains('hidden')) {
        details.classList.remove('hidden');
        icon.classList.add('rotate-90');
    } else {
        details.classList.add('hidden');
        icon.classList.remove('rotate-90');
    }
}

/**
 * Open decisions modal
 */
function openDecisionsModal() {
    const execution = appState?.state?.execution || window.currentExecution;
    if (!execution) return;

    let url = `/htmx/dashboard/${execution}/modal/decisions`;
    const slot = appState?.state?.slot;
    if (slot) url += `?slot=${slot}`;

    ModalSystem.openFromUrl('All Pending Decisions', url);
}

/**
 * Open work breakdown / tasks modal
 */
function openDependenciesModal() {
    const execution = appState?.state?.execution || window.currentExecution;
    if (!execution) return;

    let url = `/htmx/dashboard/${execution}/modal/dependencies`;
    const slot = appState?.state?.slot;
    if (slot) url += `?slot=${slot}`;

    ModalSystem.openFromUrl('Dependencies', url);
}

/**
 * Open feature detail modal
 * @param {string} projectName - Project name for API call
 * @param {string} featureId - Feature ID to fetch
 * @param {string} featureName - Feature name for modal title
 */
async function openFeatureModal(projectName, featureId, featureName) {
    if (!ModalSystem.container) ModalSystem.init();

    // Show loading state
    ModalSystem.open(featureName || 'Feature Details', `
        <div class="flex items-center justify-center py-12">
            <svg class="animate-spin h-8 w-8 text-ink-400" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
        </div>
    `);

    try {
        const response = await fetch(`/api/scope/${projectName}/feature/${featureId}`);
        const data = await response.json();

        if (window.renderFeatureModal) {
            ModalSystem.content.innerHTML = window.renderFeatureModal(data);
        } else {
            // Fallback if render function not loaded
            ModalSystem.content.innerHTML = `
                <pre class="text-xs overflow-auto">${JSON.stringify(data, null, 2)}</pre>
            `;
        }

        // Update title with actual feature name
        if (data.feature?.name) {
            ModalSystem.titleEl.textContent = data.feature.name;
        }
    } catch (error) {
        ModalSystem.content.innerHTML = `
            <div class="text-center py-12 text-ink-500">
                <p>Failed to load feature details</p>
                <p class="text-sm mt-2">${error.message}</p>
            </div>
        `;
    }
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    ModalSystem.init();
});

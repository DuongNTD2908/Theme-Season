/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { titleService } from "@web/core/browser/title_service";
import { browser } from "@web/core/browser/browser";
import { session } from "@web/session";

/**
 * Patch the title service to use the custom company page title if it exists.
 * This ensures that the custom title is not overridden by Odoo's default
 * title service when navigating between menus.
 *
 * This uses the Odoo 18 patching mechanism by overriding the service's `start` method.
 */

/**
 * This function contains the core logic to detect the current company and set the
 * custom page title if it's defined. It's designed to be robustly called from
 * different events.
 * @returns {boolean} - True if a custom title was set, false otherwise.
 */
function setCustomCompanyTitle() {
    // --- START: Robust Company ID detection ---
    // Priority: URL Hash > URL Param > Cookie > Stale Session Value.
    // This is crucial for multi-tab correctness.
    let cids = null;

    // 1. Check URL hash (Odoo's primary method for multi-tab context)
    if (browser.location.hash) {
        const hashParams = new URLSearchParams(browser.location.hash.substring(1));
        cids = hashParams.get("cids");
    }

    // 2. Check URL search params (less common, but possible)
    if (!cids && browser.location.search) {
        const searchParams = new URLSearchParams(browser.location.search);
        cids = searchParams.get("cids");
    }

    // 3. Fallback to cookie if URL provides no context.
    if (!cids) {
        const match = document.cookie.match(new RegExp('(^| )cids=([^;]+)'));
        if (match) {
            cids = decodeURIComponent(match[2]);
        }
    }
    
    let currentCompanyId;
    if (cids) {
        const firstCid = parseInt(cids.split(",")[0], 10);
        if (firstCid && session.user_companies.allowed_companies[firstCid]) {
            currentCompanyId = firstCid;
        }
    }

    // If no ID could be determined, use the (potentially stale) session value as a last resort.
    if (!currentCompanyId) {
        currentCompanyId = session.user_companies.current_company;
    }
    // --- END: Robust Company ID detection ---

    const companyData = session.user_companies.allowed_companies[currentCompanyId];

    if (companyData && companyData.page_title) {
        // Only update the DOM if the title is actually different to avoid unnecessary changes.
        if (document.title !== companyData.page_title) {
            document.title = companyData.page_title;
        }
        return true; // We've handled the title.
    }
    return false; // No custom title found, let Odoo handle it.
}

// Store the original start method before patching. This is a more robust way to call
// the original method than relying on `this._super`, which can be unreliable in Odoo 18.
const originalStart = titleService.start;
patch(titleService, {
    // We patch the `start` method to intercept how the service is initialized.
    start(...args) {
        // Call the original `start` manually using the stored reference.
        const originalService = originalStart.apply(this, args);
        const originalSetParts = originalService.setParts;

        // 1. Patch the main method for navigation inside Odoo
        originalService.setParts = (parts) => {
            const wasTitleSet = setCustomCompanyTitle();
            if (!wasTitleSet) {
                // If no custom title, fall back to Odoo's default behavior.
                originalSetParts.call(originalService, parts);
            }
        };

        // 2. Add listeners to handle tab switching (visibility and focus changes)
        // This is to fight against Odoo's own listener that resets the title.
        const onFocusOrVisible = () => {
            // We use requestAnimationFrame to ensure our title update happens
            // after Odoo's own synchronous event handlers have finished.
            requestAnimationFrame(setCustomCompanyTitle);
        };

        browser.addEventListener("visibilitychange", () => {
            if (document.visibilityState === "visible") {
                onFocusOrVisible();
            }
        });

        browser.addEventListener("focus", onFocusOrVisible);

        // 3. Set the title on initial load
        onFocusOrVisible();

        return originalService;
    },
});
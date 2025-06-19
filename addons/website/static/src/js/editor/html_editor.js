import { LinkPopover } from "@html_editor/main/link/link_popover";
import { rpc } from "@web/core/network/rpc";
import { _t } from "@web/core/l10n/translation";
import { AutoComplete } from "@web/core/autocomplete/autocomplete";
import { patch } from "@web/core/utils/patch";
import { getCSSVariableValue } from "@html_editor/utils/formatting";
import { useChildRef } from "@web/core/utils/hooks";
import wUtils from "@website/js/utils";
import { useEffect } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";

/**
 * The goal of this patch is to handle the URL autocomplete in the LinkPopover
 * component. The URL autocomplete is used to suggest internal links, anchors.
 * Before, the autocomplete was implemented as another OWL app. Now with this
 * patch, URL autocomplete is implemented as a child component.
 */

/**
 * this class is used to create a new autocomplete component that will be used
 * in the LinkPopover component. Similar with AutoCompleteWithPages but it has
 * two new props:
 * - inputClass: to change the style of the input element in autocomplete
 * - updateValue: to update the URL of the link element
 */
export class AutoCompleteInLinkPopover extends AutoComplete {
    static props = {
        ...AutoComplete.props,
        inputClass: { type: String, optional: true },
        updateValue: { type: Function, optional: true },
    };
    static template = "website.AutoCompleteInLinkPopover";

    // overwrite the div class to avoid breaking the popover style
    get autoCompleteRootClass() {
        return `${super.autoCompleteRootClass} col`;
    }

    // apply classes on the input element in autocomplete
    get inputClass() {
        return this.props.inputClass || "o_input pe-3";
    }

    /**
     * @override
     */
    onInput() {
        super.onInput();
        this.props.updateValue(this.targetDropdown.value);
    }
}

patch(LinkPopover, {
    components: { ...LinkPopover.components, AutoCompleteInLinkPopover },
});

/* patch the LinkPopover component to maintain the option source for the
 * AutoCompleteInLinkPopover component. Also we make sure state.url is updated
 * when the user enters text in the autocomplete and selects an option from the
 * autocomplete.
 */
patch(LinkPopover.prototype, {
    setup() {
        super.setup();
        this.urlRef = useChildRef();
        useEffect(
            (el) => {
                if (el && this.state.label) {
                    el.focus();
                }
            },
            () => [this.urlRef.el]
        );
    },

    get sources() {
        return [this.optionsSource];
    },

    get optionsSource() {
        return {
            placeholder: _t("Loading..."),
            options: this.loadOptionsSource.bind(this),
            optionSlot: "urlOption",
        };
    },

    async loadOptionsSource(term) {
        const makeItem = (item) => ({
            cssClass: "ui-autocomplete-item",
            label: item.label,
            onSelect: this.onSelect.bind(this, item.value),
            data: { icon: item.icon || false, isCategory: false },
        });

        if (term[0] === "#") {
            const anchors = await wUtils.loadAnchors(
                term,
                this.props.linkElement.ownerDocument.body
            );
            return anchors.map((anchor) => makeItem({ label: anchor, value: anchor }), this);
        } else if (term.startsWith("http") || term.length === 0) {
            // avoid useless call to /website/get_suggested_links
            return [];
        }

        const res = await rpc("/website/get_suggested_links", {
            needle: term,
            limit: 15,
        });
        const choices = [];
        for (const page of res.matching_pages) {
            choices.push(makeItem(page));
        }
        for (const other of res.others) {
            if (other.values.length) {
                choices.push({
                    cssClass: "ui-autocomplete-category",
                    label: other.title,
                    data: { icon: false, isCategory: true },
                });
                for (const page of other.values) {
                    choices.push(makeItem(page));
                }
            }
        }
        return choices;
    },
    computeColorsData() {
        const linkEl = this.props.linkElement;
        if (!this.props.allowCustomStyle) {
            return super.computeColorsData();
        }
        /**
         * Get the most relevant color combination number for an element.
         *
         * Logic:
         * - Walks up the DOM tree from the given element.
         * - Priority rules:
         *   1. If an element has a `o_ccX` class → use its number.
         *   2. If element is a special block (`Header`, `Footer`, `Copyright`)
         *      → use its CSS variable (`--menu`, `--footer`, `--copyright`).
         * - Tracks two things:
         *   - `closestCcNum`: the first valid number found when traversing
         *                     upward.
         *   - `highestCcNum`: the largest valid number found among all
         *                     ancestors.
         * - Returns the max between closest and highest (so grandparents can
         *   override), or `"1"` as a fallback if none are found.
         *
         * @param {HTMLElement} el - Starting element.
         * @returns {string} Color combination number as a string.
         */
        const getClosestColorCombinationNum = (el) => {
            const getCcNum = (element) => {
                // Case 1: Check if element has o_ccX class
                const ccClass = [...(element.classList || [])].find((cls) => /^o_cc\d+$/.test(cls));
                if (ccClass) {
                    return ccClass.slice(4);
                }

                // Case 2: Header / Footer / Copyright with CSS variables
                const dataName = element.dataset?.name;
                if (dataName === "Header" || dataName === "Footer" || dataName === "Copyright") {
                    const rootStyles = window.top.getComputedStyle(element);
                    if (dataName === "Header") {
                        return rootStyles.getPropertyValue("--menu").trim() || "1";
                    }
                    if (dataName === "Footer") {
                        return rootStyles.getPropertyValue("--footer").trim() || "1";
                    }
                    if (dataName === "Copyright") {
                        return rootStyles.getPropertyValue("--copyright").trim() || "1";
                    }
                }

                return null;
            };

            let current = el;
            let closestCcNum = null;
            let highestCcNum = null;

            while (current) {
                const ccNum = getCcNum(current);
                if (ccNum) {
                    const num = parseInt(ccNum);

                    // First cc element we find is the closest
                    if (closestCcNum === null) {
                        closestCcNum = num;
                    }

                    // Keep track of highest numbered
                    if (!highestCcNum || num > highestCcNum) {
                        highestCcNum = num;
                    }
                }
                current = current.parentElement;
            }

            // Return the greater of closest and highest numbered, or fallback to 1
            if (closestCcNum && highestCcNum) {
                return Math.max(closestCcNum, highestCcNum).toString();
            } else if (closestCcNum || highestCcNum) {
                return (closestCcNum || highestCcNum).toString();
            } else {
                return "1";
            }
        };
        const comboNum = getClosestColorCombinationNum(
            linkEl.isConnected ? linkEl : this.props.containerElement
        );

        const rootStyles = window.top.getComputedStyle(window.top.document.documentElement);
        const getVar = (key) =>
            getCSSVariableValue(`${comboNum}-${key}`, rootStyles).replace(/^'|'$/g, "");

        const colors = super.computeColorsData();

        // Update link color
        const linkIdx = colors.findIndex((c) => c.type === "link");
        if (linkIdx !== -1) {
            colors[linkIdx] = {
                ...colors[linkIdx],
                style: `color: ${getVar("link")};`,
            };
        }

        // Update primary button
        const primaryIdx = colors.findIndex((c) => c.type === "primary");
        if (primaryIdx !== -1) {
            colors[primaryIdx] = {
                ...colors[primaryIdx],
                className: "btn btn-sm",
                style: `background-color: ${getVar("btn-primary")}; color: ${getVar(
                    "btn-primary-text"
                )};`,
            };
        }

        // Update secondary button
        const secondaryIdx = colors.findIndex((c) => c.type === "secondary");
        if (secondaryIdx !== -1) {
            colors[secondaryIdx] = {
                ...colors[secondaryIdx],
                className: "btn btn-sm",
                style: `background-color: ${getVar("btn-secondary")}; color: ${getVar(
                    "btn-secondary-text"
                )};`,
            };
        }

        return colors;
    },

    onSelect(value) {
        this.state.url = value;
        this.onChange();
    },

    updateValue(val) {
        this.state.url = val;
        this.onChange();
    },
    onClickForcePreviewMode(ev) {
        if (this.props.linkElement.href) {
            const currentUrl = new URL(this.props.linkElement.href);
            if (
                browser.location.hostname === currentUrl.hostname &&
                !currentUrl.pathname.startsWith("/odoo") &&
                !currentUrl.pathname.startsWith("/web") &&
                !currentUrl.pathname.startsWith("/@/")
            ) {
                ev.preventDefault();
                currentUrl.pathname = `/@${currentUrl.pathname}`;
                browser.open(currentUrl);
            }
        }
    },
});

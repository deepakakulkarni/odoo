import { Interaction } from "@web/public/interaction";
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";

export class AnnouncementScroll extends Interaction {
    static selector = ".s_announcement_scroll";

    dynamicContent = {
        _root: {
            "t-att-class": () => ({
                "s_announcement_scroll_ready": this.announcementScrollReady,
                "s_announcement_scroll_in_viewport": this.announcementScrollInViewport,
                "s_announcement_scroll_page_scrolling": this.announcementScrollPageScrolling,
            }),
        },
        _window: {
            "t-on-resize": this.debounced(this.onResize, 100),
            "t-on-scroll": this.throttled(this.onScroll),
        },
        ".s_announcement_scroll_marquee_container": {
            "t-att-style": () => ({
                "transform": `translateX(${this.parallaxPosition}%)`
            }),
        },
    }

    setup() {
        this.marqueeContainerEl = this.el.querySelector('.s_announcement_scroll_marquee_container');
        this.marqueeItemEl = this.el.querySelector('.s_announcement_scroll_marquee_item');
        this.marqueeContainerElWidth = this.marqueeContainerEl.offsetWidth;
        this.marqueeItemElWidth = 0;
        this.parallaxPosition = -50;
        this.lastScrollY = window.scrollY;
        this.marqueeCloneEls = [];
        this.scrollingTimeout = null;
    }

    start() {
        this.el.style.setProperty('--marquee-item-font-size', `${this.el.dataset.marqueeFontSize}`);
        this.marqueeItemEl.textContent = this.el.dataset.scrollcontent || _t("Write your text ");
        if (!this.el.dataset.scrollcontent) {
            this.el.dataset.scrollcontent = _t("Write your text ");
        }
        this.marqueeItemElWidth = this.marqueeItemEl.offsetWidth;
        this.marqueeContainerEl.style.setProperty("--marquee-item-size", this.marqueeItemElWidth);
        this.updateMarqueeLayout();
        this.announcementScrollInViewport = this.isElementInViewport();
        // The animation should start when the computation is done,
        // else the first element will be already further than its clones
        this.announcementScrollReady = true;
        this.updateContent();
    }

    /**
     * Handles window resize events by recalculating dimensions and updating the
     * marquee layout.
     */
    onResize() {
        this.announcementScrollReady = false;
        this.updateContent();
        this.marqueeItemElWidth = this.marqueeItemEl.offsetWidth;
        this.marqueeContainerElWidth = this.marqueeContainerEl.offsetWidth;
        this.updateMarqueeLayout();
        this.announcementScrollReady = true;
    }

    /**
     * Handles scroll events for parallax effect when enabled.
     */
    onScroll() {
        if (!this.el.classList.contains('s_announcement_scroll_parallax')) {
            return;
        }
        if (this.isElementInViewport()) {
            this.announcementScrollInViewport = true;
            this.announcementScrollPageScrolling = true;
            clearTimeout(this.scrollingTimeout);
            this.scrollingTimeout = this.waitForTimeout(() => {
                this.announcementScrollPageScrolling = false;
            }, 200);
            const scrollDelta = window.scrollY - this.lastScrollY;
            // One viewport worth of scroll (window.innerHeight) equals
            // 50% parallax movement
            this.el.classList.contains('s_announcement_scroll_direction_right') ?
                this.parallaxPosition += (scrollDelta / window.innerHeight) * 50 :
                this.parallaxPosition -= (scrollDelta / window.innerHeight) * 50;
            this.lastScrollY = window.scrollY;
        } else {
            // Reset parallax position when element is not in viewport
            this.announcementScrollInViewport = false;
            this.parallaxPosition = -50;
        }
    }

    destroy() {
        this.removeCloneEls();
        this.marqueeContainerEl.style.removeProperty('--marquee-item-size');
    }

    /**
     * Updates the marquee layout by calculating the items per container and
     * cloning items as needed.
     */
    updateMarqueeLayout() {
        // Remove existing clones first
        this.removeCloneEls();
        const itemsPerContainer = Math.ceil(this.marqueeContainerElWidth / this.marqueeItemElWidth);
        if (this.el.dataset.scrollcontent) {
            // * 2 to have 200% of the container width,
            // + 1 for the reverse animation
            // (see o-marquee-scroll-left-infinite in 000.scss)
            const cloneCount = itemsPerContainer * 2 + 1;
            for (let i = 0; i < cloneCount; i++) {
                const clone = this.marqueeItemEl.cloneNode(true);
                clone.classList.add('s_announcement_scroll_marquee_item_clone');
                this.marqueeContainerEl.appendChild(clone);
                this.marqueeCloneEls.push(clone);
            }
        }
    }

    /**
     * Checks if the marquee container is currently visible in the viewport.
     *
     * @returns {boolean}
     */
    isElementInViewport() {
        const rect = this.marqueeContainerEl.getBoundingClientRect();
        return (
            rect.top < window.innerHeight && rect.bottom > 0 &&
            rect.left < window.innerWidth && rect.right > 0
        );
    }

    removeCloneEls() {
        this.marqueeCloneEls.forEach(el => el.remove());
        this.marqueeCloneEls = [];
    }
}

registry
    .category("public.interactions")
    .add("website.announcement_scroll", AnnouncementScroll);

registry
    .category("public.interactions.edit")
    .add("website.announcement_scroll", {
        Interaction: AnnouncementScroll,
    });

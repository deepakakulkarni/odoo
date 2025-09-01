import { patch } from '@web/core/utils/patch';
import { WebsiteSale } from '@website_sale/interactions/website_sale';

patch(WebsiteSale.prototype, {
    /**
     * Toggles the add to cart button depending on the possibility of the
     * current combination.
     *
     * @override
     */
    _toggleDisable(parent, isCombinationPossible) {
        super._toggleDisable(...arguments);
        parent.querySelector('button[name="comparison_add_to_cart"]')?.classList?.toggle(
            'disabled', !isCombinationPossible
        );
    },
});

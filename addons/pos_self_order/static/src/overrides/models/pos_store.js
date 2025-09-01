import { PosStore } from "@point_of_sale/app/store/pos_store";
import { patch } from "@web/core/utils/patch";
import { PosOrder } from "@point_of_sale/app/models/pos_order";

patch(PosStore.prototype, {
    async getServerOrders() {
        if (this.session._self_ordering) {
            await this.loadServerOrders([
                ["company_id", "=", this.config.company_id.id],
                ["state", "=", "draft"],
                "|",
                ["pos_reference", "ilike", "Kiosk"],
                ["pos_reference", "ilike", "Self-Order"],
                ["table_id", "=", false],
            ]);
        }

        return await super.getServerOrders(...arguments);
    },
    _shouldLoadOrders() {
        return super._shouldLoadOrders() || this.session._self_ordering;
    },
});

patch(PosOrder.prototype, {
    setup() {
        super.setup(...arguments);
        if (this.pos_reference?.startsWith("Self-Order")) {
            this.tracking_number = "S" + this.tracking_number;
        }
    },
<<<<<<< 1f016496f27b97e9947e755044bd9b6c63d4967b
||||||| fe2d00a8725bc59a3ffa3734d51bac6566a2a67d

    defaultTableNeeded(options) {
        return (
            super.defaultTableNeeded(...arguments) &&
            !this.name.includes("Kiosk") &&
            !this.name.includes("Self-Order")
        );
    },

    updateSequenceNumber(json){
        if(!json.name.startsWith('Self-Order')) {
            super.updateSequenceNumber(json);
        }
    }
=======

    export_as_JSON() {
        var json = super.export_as_JSON();
        if (this.table_stand_number) {
            json.table_stand_number = this.table_stand_number;
        }
        return json;
    },

    init_from_JSON(json) {
        super.init_from_JSON(...arguments);
        this.table_stand_number = json.table_stand_number;
    },

    defaultTableNeeded(options) {
        return (
            super.defaultTableNeeded(...arguments) &&
            !this.name.includes("Kiosk") &&
            !this.name.includes("Self-Order")
        );
    },

    updateSequenceNumber(json){
        if(!json.name.startsWith('Self-Order')) {
            super.updateSequenceNumber(json);
        }
    }
>>>>>>> 8d354766cc45948d1a48669487dda3a6d61542c5
});

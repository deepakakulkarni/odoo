import { registry } from "@web/core/registry";

import { accountProductCatalogKanbanView } from "@account/components/product_catalog/kanban_view";
import { PurchaseProductCatalogKanbanRenderer } from "./kanban_renderer.js";

export const purchaseProductCatalogKanbanView = {
    ...accountProductCatalogKanbanView,
    Renderer: PurchaseProductCatalogKanbanRenderer,
};

registry.category("views").add("purchase_product_kanban_catalog", purchaseProductCatalogKanbanView);

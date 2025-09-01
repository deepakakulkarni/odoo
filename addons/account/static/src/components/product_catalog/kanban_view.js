import { productCatalogKanbanView } from "@product/product_catalog/kanban_view";
import { registry } from "@web/core/registry";

import { AccountProductCatalogKanbanModel } from "./kanban_model";
import { AccountProductCatalogSearchModel } from "./search/search_model";
import { AccountProductCatalogSearchPanel} from "./search/search_panel";

export const accountProductCatalogKanbanView = {
    ...productCatalogKanbanView,
    Model: AccountProductCatalogKanbanModel,
    SearchModel: AccountProductCatalogSearchModel,
    SearchPanel: AccountProductCatalogSearchPanel,
};

registry.category("views").add("account_product_kanban_catalog", accountProductCatalogKanbanView);

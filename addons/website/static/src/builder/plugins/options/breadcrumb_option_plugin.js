import { BaseOptionComponent } from "@html_builder/core/utils";
import { BaseVisibilityOption } from "./base_visibility_option_plugin";

export class BreadCrumbOption extends BaseOptionComponent {
    static template = "website.BreadCrumbOption";
    static components = {
        BaseVisibilityOption,
    };
    static props = {
        doesPageOptionExist: Function,
    };
}

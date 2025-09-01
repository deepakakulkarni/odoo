import { removePaddingClasses } from "@html_builder/utils/utils";
import { Plugin } from "@html_editor/plugin";
import { registry } from "@web/core/registry";

class SeparatorOptionPlugin extends Plugin {
    static id = "separatorOption";
    resources = {
        builder_options: [
            {
                template: "html_builder.SeparatorOption",
                selector: ".s_hr",
                applyTo: "hr",
            },
        ],
        dropzone_selector: {
            selector: ".s_hr",
            dropNear: "p, h1, h2, h3, blockquote, .s_hr",
        },
        so_content_addition_selector: [".s_hr"],
        is_movable_selector: { selector: ".s_hr", direction: "vertical" },
        on_snippet_dropped_handlers: this.onSnippetDropped.bind(this),
    };

    onSnippetDropped({ snippetEl, dragState }) {
        if (snippetEl.matches(".s_hr")) {
            // Remove the padding when dropped as a grid item.
            if (dragState.draggedEl.classList.contains("o_grid_item")) {
                removePaddingClasses(snippetEl);
            }
        }
    }
}
registry.category("builder-plugins").add(SeparatorOptionPlugin.id, SeparatorOptionPlugin);

import { Component, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import {
    badgeSelectionField,
    BadgeSelectionField,
} from "@web/views/fields/badge_selection/badge_selection_field";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class KanbanRottingField extends Component {
    static props = {
        ...standardFieldProps,
    };
    static template = "mail.KanbanRottingField";

    async setup() {
        // Preprocess all sentences as childless strings so they're easier to format in the DOM
        this.sentences = useState({
            shorthand: _t("%sd", this.props.record.data.rotting_days),
        });

        const rotDays = this.props.record.data.rotting_days;
        switch (this.env.config.resModel) {
            case "crm.lead":
                this.title = _t("This lead has been stuck in this stage for %s days.", rotDays);
                break;
            case "hr.applicant":
                this.title = _t("This applicant has been stuck in this stage for %s days.", rotDays);
                break;
            case "project.task":
                this.title = _t("This task has been stuck in this stage for %s days.", rotDays);
                break;
            default:
                this.title = _t("This record has been stuck in this stage for %s days.", rotDays);
        }
    }
}

export class ListBadgeSelectionRotting extends BadgeSelectionField {
    static template = "mail.ListBadgeSelectionRotting";
    setup() {
        super.setup();
        // As this widget is appended to another field's value, we display no additional title to prevent title overlap
        this.sentences = useState({
            shorthand: _t("%sd", this.props.record.data.rotting_days),
        });
    }
}

registry.category("fields").add("kanban.rotting", {
    component: KanbanRottingField,
});

registry.category("fields").add("list.badge_rotting", {
    ...badgeSelectionField,
    component: ListBadgeSelectionRotting,
});

import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import {
    statusBarDurationField,
    StatusBarDurationField,
} from "@mail/views/fields/statusbar_duration/statusbar_duration_field";

export class RottingStatusBarDurationField extends StatusBarDurationField {
    static template = "mail.RottingStatusBarDurationField";

    setup() {
        super.setup();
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

export const rottingStatusBarDurationField = {
    ...statusBarDurationField,
    component: RottingStatusBarDurationField,
};

registry.category("fields").add("rotting_statusbar_duration", rottingStatusBarDurationField);

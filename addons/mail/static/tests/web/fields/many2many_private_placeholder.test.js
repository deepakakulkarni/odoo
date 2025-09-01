import { describe, expect, test } from "@odoo/hoot";
import { defineMailModels, start, startServer } from "@mail/../tests/mail_test_helpers";
import { contains, getService, switchView } from "@web/../tests/web_test_helpers";

defineMailModels();
describe.current.tags("desktop");

test("placeholder_private widget displays the appropriate private label across views", async () => {
    const pyEnv = await startServer();
    pyEnv["mail.canned.response"].create([{ source: "hello" }]);
    await start();
    await getService("action").doAction({
        res_model: "mail.canned.response",
        type: "ir.actions.act_window",
        views: [
            [false, "list"],
            [false, "form"],
            [false, "kanban"],
        ],
    });
    const selector = `div[name='group_ids']`;

    expect(`.o_control_panel_navigation .o_cp_switch_buttons`).toHaveCount(1);
    expect(`.o_switch_view`).toHaveCount(2);

    // list view
    expect(".o_list_view .o_content").toHaveCount(1);
    expect(selector).toHaveCount(1);
    expect(`${selector} span.text-muted`).toHaveCount(1);
    expect(`${selector} span.text-muted i.fa-lock`).toHaveCount(1);
    expect(`${selector} span.text-muted`).toHaveText("Private");

    // kanban view
    await switchView("kanban");
    expect(".o_kanban_view .o_content").toHaveCount(1);
    expect(selector).toHaveCount(1);
    expect(`${selector} span.text-muted`).toHaveCount(1);
    expect(`${selector} span.text-muted i.fa-lock`).toHaveCount(1);
    expect(`${selector} span.text-muted`).toHaveText("Private");

    // form view
    await contains(".o_control_panel_main_buttons .o-kanban-button-new").click();
    expect(`.o_form_view .o_content`).toHaveCount(1);
    expect(selector).toHaveCount(1);
    expect(`${selector} input`).toHaveCount(1);
    expect(`${selector} input`).toHaveAttribute("placeholder", "Private");
});

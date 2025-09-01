import { ScheduledMessage } from "@mail/chatter/web/scheduled_message_model";
import { patch } from "@web/core/utils/patch";

patch(ScheduledMessage.prototype, {
    async cancel() {
        await this.store.env.services.orm.call("mail.scheduled.message", "post_log_note_at_unlink", [
            this.id,
        ]);
        super.cancel();
    }
})

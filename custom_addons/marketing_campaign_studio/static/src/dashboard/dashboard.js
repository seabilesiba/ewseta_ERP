/** @odoo-module */

import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { Component, onWillStart, useState } from "@odoo/owl";

export class CampaignDashboard extends Component {
    static template = "marketing_campaign_studio.Dashboard";
    static props = { ...standardActionServiceProps };

    setup() {
        this.orm = useService("orm");
        this.state = useState({ loading: true, data: {} });
        onWillStart(async () => {
            this.state.data = await this.orm.call("marketing.campaign.dashboard", "get_dashboard_data", []);
            this.state.loading = false;
        });
    }
}

registry.category("actions").add("marketing_campaign_studio.dashboard", CampaignDashboard);

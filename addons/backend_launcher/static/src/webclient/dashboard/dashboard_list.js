/** @odoo-module */
import { registry } from "@web/core/registry";
import { listView } from "@web/views/list/list_view";
import { ListController } from "@web/views/list/list_controller";
import { useService } from "@web/core/utils/hooks";

// 1. Kế thừa ListController để thêm hàm xử lý nút bấm
class DashboardListController extends ListController {
    setup() {
        super.setup();
        this.orm = useService("orm");
        this.action = useService("action");
    }

    async onRefreshDashboard() {
        // Gọi hàm python refresh_dashboard_data
        await this.orm.call("dashboard.overview", "refresh_dashboard_data", []);
        
        // Reload lại giao diện sau khi chạy xong
        await this.model.load();
    }
}

// 2. Định nghĩa View mới dùng Controller trên và Template nút bấm riêng
export const dashboardListView = {
    ...listView,
    Controller: DashboardListController,
    buttonTemplate: "backend_launcher.DashboardButtons", // Tên template XML bên dưới
};

// 3. Đăng ký vào registry
registry.category("views").add("dashboard_overview_list", dashboardListView);
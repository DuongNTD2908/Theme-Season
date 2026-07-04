/** @odoo-module **/

import { registry } from "@web/core/registry";

export const themeLiveUpdateService = {
    dependencies: ["bus_service", "action"],
    start(env, { bus_service, action }) {
        // 1. Đăng ký kênh lắng nghe 'add_theme_updates'
        bus_service.addChannel("add_theme_updates");

        // 2. Lắng nghe sự kiện
        bus_service.subscribe("notification", (notifications) => {
            for (const { type, payload } of notifications) {
                if (type === "simple_notification" && payload && payload.type === 'update_theme_css') {
                    console.log("[ThemeManager] Received live update...");
                    
                    // 3. Tìm hoặc tạo thẻ style để chứa CSS
                    // ID này nên khác với ID mặc định của Odoo để đảm bảo độ ưu tiên (ghi đè)
                    const styleId = "add_theme_manager_live_css";
                    let styleTag = document.getElementById(styleId);
                    
                    if (!styleTag) {
                        styleTag = document.createElement("style");
                        styleTag.id = styleId;
                        document.head.appendChild(styleTag);
                    }
                    
                    // 4. Cập nhật nội dung CSS ngay lập tức
                    styleTag.innerHTML = payload.css;
                    
                    // 5. Reload view nếu đang ở màn hình add.customize để cập nhật trạng thái Active
                    const controller = action.currentController;
                    const resModel = (controller && controller.action && controller.action.res_model) ||
                                     (controller && controller.props && controller.props.resModel);

                    if (resModel === 'add.customize') {
                        // Thêm delay nhỏ (250ms) để đảm bảo Transaction DB đã commit xong
                        // trước khi reload view, giúp hiển thị đúng trạng thái Active/Inactive
                        setTimeout(() => {
                            action.doAction({ type: 'ir.actions.client', tag: 'reload' });
                        }, 250);
                    }
                    
                    // (Tùy chọn) Nếu bạn muốn cập nhật cả Title/Slot mà không reload
                    // Bạn có thể bắn thêm event hoặc thao tác DOM tại đây
                }
            }
        });
    },
};

// Đăng ký service để nó tự chạy khi Odoo load
registry.category("services").add("themeLiveUpdateService", themeLiveUpdateService);

/** @odoo-module */
import { patch } from '@web/core/utils/patch';
import { WebClient } from '@web/webclient/webclient';
import { onMounted } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";

patch(WebClient.prototype, {
    setup() {
        super.setup();
        
        onMounted(() => {
            // Định nghĩa hàm xóa mask an toàn
            const removeMask = () => {
                const mask = document.getElementById("mk_loading_mask");
                if (mask) {
                    mask.style.transition = "opacity 0.5s ease-out";
                    mask.style.opacity = "0";
                    browser.setTimeout(() => {
                        if (mask && mask.parentNode) {
                            mask.parentNode.removeChild(mask);
                        }
                    }, 500);
                }
            };

            // 1. Logic chính: Kiểm tra Navbar (chỉ cần Navbar hiển thị là giao diện đã ổn định)
            const checkAndRemove = setInterval(() => {
                const navbar = document.querySelector(".o_navbar");
                // Nếu thấy navbar hoặc action_manager có nội dung --> Remove mask
                if (navbar) {
                    clearInterval(checkAndRemove);
                    // Hư cấu thêm 100ms để chắc chắn browser đã paint xong
                    browser.setTimeout(() => {
                        window.requestAnimationFrame(removeMask);
                    }, 600);
                }
            }, 50);

            // 2. Fallback an toàn: Sau 3 giây chắc chắn remove dù thế nào đi nữa
            browser.setTimeout(() => {
                clearInterval(checkAndRemove);
                removeMask();
            }, 3000);
        });
    }
});

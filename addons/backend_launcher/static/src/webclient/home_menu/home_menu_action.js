/** @odoo-module */
import { registry } from "@web/core/registry";
import { Component, useState, useRef, onMounted, onWillUnmount } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { url } from "@web/core/utils/urls";
import { session } from "@web/session";
import { AppsPanel } from "../appsmenu/appsmenu";
import { ParticleEffect } from "@backend_launcher/js/particle_effect";
import { WebClient } from "@web/webclient/webclient";
import { patch } from "@web/core/utils/patch";

export class HomeMenuAction extends Component {
    static components = { AppsPanel };
    static template = "backend_launcher.HomeMenuAction"; // Di chuyển vào trong class cho gọn

    setup() {
        this.companyService = useService("company");
        this.actionService = useService("action");
        this.menuService = useService("menu");
        this.rootRef = useRef("root");
        this.particleEffect = null;

        this.state = useState({
            backgroundImageUrl: this._getBackgroundImageUrl(),
        });

        onMounted(() => {
            this.initParticleEffect();
            // [FIX] Đảm bảo class ẩn navbar được thêm vào (logic từ các câu hỏi trước)
            document.body.classList.add("mk_hide_navbar_items");
        });
        
        onWillUnmount(() => {
            this.stopParticleEffect();
            // [FIX] Khi thoát Home Menu thì phải hiện lại Navbar ngay
            document.body.classList.remove("mk_hide_navbar_items");
        });
    }

    _getBackgroundImageUrl() {
        const company = this.companyService.currentCompany;
        if (company.has_background_image) {
            return url("/web/image", {
                model: "res.company",
                field: "background_image",
                id: company.id,
            });
        }
        return url("/backend_launcher/static/src/img/bg.jpg");
    }

    async close() {
        // [FIX LOGIC] Xử lý nút Close thông minh hơn
        // 1. Thử restore Controller cũ
        try {
            await this.actionService.restore();
        } catch (error) {
            // Nếu không restore được (Stack rỗng) -> Mở App đầu tiên
            this._openFirstApp();
        }
    }

    _openFirstApp() {
        const firstApp = this.menuService.getApps()[0];
        if (firstApp) {
            this.menuService.selectMenu(firstApp);
        } else {
            // Trường hợp cực đoan: User không có quyền truy cập App nào
            // Reload lại trang để Odoo tự xử lý
            window.location.reload();
        }
    }

    initParticleEffect() {
        const currentCompanyId = this.companyService.currentCompany.id;
        // Kiểm tra an toàn null/undefined cho user_companies
        const companyData = session.user_companies?.allowed_companies?.[currentCompanyId];
        const particleConfig = companyData?.particle_config || { enabled: false };

        if (particleConfig.enabled && this.rootRef.el) {
            this.particleEffect = new ParticleEffect(particleConfig);
            this.particleEffect.start(this.rootRef.el);
        }
    }

    stopParticleEffect() {
        if (this.particleEffect) {
            this.particleEffect.stop();
            this.particleEffect = null;
        }
    }
}

// Đăng ký action
registry.category("actions").add("backend_launcher.action_home_menu", HomeMenuAction);

// [FIX QUAN TRỌNG] Patch WebClient an toàn hơn
patch(WebClient.prototype, {
    async _loadDefaultApp() {
        // Sử dụng cờ clear_breadcrumbs: true để Odoo biết đây là Root Action mới
        // Điều này ngăn chặn việc nút "Home" cũ vẫn hiện trên thanh điều hướng
        return this.actionService.doAction("backend_launcher.action_home_menu", {
            clear_breadcrumbs: true,
        });
    },
});
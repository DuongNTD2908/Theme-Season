/** @odoo-module **/

import { session } from "@web/session";
import { browser } from "@web/core/browser/browser";

(function () {
    // 1. Lấy ID công ty đang chọn hiện tại
    let currentCompanyId = session.user_companies.current_company;

    // [FIX] Ưu tiên lấy từ URL cids nếu có (để đảm bảo đúng context khi switch company)
    const searchParams = new URLSearchParams(browser.location.search);
    let cids = searchParams.get("cids");

    // [FIX] Kiểm tra thêm trong hash nếu search param không có (Odoo thường để cids trong hash)
    if (!cids && browser.location.hash) {
        const hashParams = new URLSearchParams(browser.location.hash.substring(1));
        cids = hashParams.get("cids");
    }

    // [FIX] Nếu URL không có, kiểm tra Cookie (Source of truth khi reload mà URL chưa cập nhật)
    if (!cids) {
        const match = document.cookie.match(new RegExp('(^| )cids=([^;]+)'));
        if (match) {
            cids = decodeURIComponent(match[2]);
        }
    }

    if (cids) {
        const firstCid = parseInt(cids.split(',')[0]);
        if (firstCid && session.user_companies.allowed_companies[firstCid]) {
            currentCompanyId = firstCid;
        }
    }
    
    // 2. Lấy dữ liệu của công ty đó trong allowed_companies
    // (Dữ liệu này đã được ir_http.py bơm vào)
    const companyData = session.user_companies.allowed_companies[currentCompanyId];

    if (!companyData) {
        console.warn("[Theme] Không tìm thấy dữ liệu công ty hiện tại.");
        return;
    }

    // 3. Lấy cả 2 loại CSS Content
    const themeCssContent = companyData.seasonal_theme_css || "";
    const layoutCssContent = companyData.layout_css || "";
    
    console.log(`[Theme] Đang tải CSS cho Company ID ${currentCompanyId}...`);
    console.log(`  - Theme CSS: ${themeCssContent.length} chars`);
    console.log(`  - Layout CSS: ${layoutCssContent.length} chars`);

    // 4. Xử lý thẻ Style cho THEME
    const themeStyleId = "mk-global-theme-style";
    const oldThemeStyle = document.getElementById(themeStyleId);
    if (oldThemeStyle) {
        oldThemeStyle.remove();
    }
    if (themeCssContent) {
        const style = document.createElement('style');
        style.id = themeStyleId;
        style.type = "text/css";
        style.appendChild(document.createTextNode(themeCssContent));
        document.head.appendChild(style);
    }

    // 5. Xử lý thẻ Style cho LAYOUT
    const layoutStyleId = "mk-global-layout-style";
    const oldLayoutStyle = document.getElementById(layoutStyleId);
    if (oldLayoutStyle) {
        oldLayoutStyle.remove();
    }
    if (layoutCssContent) {
        const style = document.createElement('style');
        style.id = layoutStyleId;
        style.type = "text/css";
        style.appendChild(document.createTextNode(layoutCssContent));
        document.head.appendChild(style);
    }

    // 6. Log kết quả
    if (themeCssContent || layoutCssContent) {
        console.log("[Theme] Đã áp dụng giao diện thành công!");
    } else {
        console.log("[Theme] Không có CSS nào được cấu hình cho công ty này.");
    }

    // 7. Cập nhật Favicon (Logo trên Tab)
    if (companyData.favicon_url) {
        const links = document.querySelectorAll("link[rel*='icon']");
        links.forEach(link => {
            link.href = companyData.favicon_url;
        });
        // Nếu chưa có thẻ link icon nào thì tạo mới (fallback)
        if (links.length === 0) {
            const link = document.createElement('link');
            link.rel = 'shortcut icon';
            link.href = companyData.favicon_url;
            document.head.appendChild(link);
        }
    }
})();
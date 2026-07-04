/** @odoo-module **/

import { session } from "@web/session";
import { whenReady } from "@odoo/owl";

// ID cho thẻ <style> của chúng ta
const THEME_STYLE_ID = 'seasonal-theme-style-id';

/**
 * Hàm này đọc CSS từ session và chèn vào <head>
 */
async function applySeasonalTheme() {
    const seasonalCSS = session.seasonal_theme_css || "";
    let styleTag = document.getElementById(THEME_STYLE_ID);

    if (seasonalCSS) {
        if (!styleTag) {
            // Nếu thẻ style chưa tồn tại, tạo mới
            styleTag = document.createElement('style');
            styleTag.id = THEME_STYLE_ID;
            styleTag.type = 'text/css';
            document.head.appendChild(styleTag);
        }
        // Cập nhật nội dung CSS
        styleTag.innerHTML = seasonalCSS;
    } else if (styleTag) {
        // Nếu không có CSS mùa (ví dụ: đã bị xóa), hãy gỡ thẻ style
        styleTag.remove();
    }
}

// Chạy hàm này khi DOM đã sẵn sàng
whenReady(applySeasonalTheme);
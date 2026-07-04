/** @odoo-module **/

// File: backend_launcher/static/src/js/website_home_menu.js

// [ADD] Inject CSS để ẩn hoàn toàn dropdown menu của Odoo
// Điều này đảm bảo dù Bootstrap có kích hoạt thì menu cũng không hiển thị
const style = document.createElement('style');
style.innerHTML = `
    .o_frontend_to_backend_apps_menu {
        display: none !important;
    }
`;
document.head.appendChild(style);

// Lắng nghe sự kiện click trên toàn bộ document ở phase capture (sớm nhất)
document.addEventListener("click", (ev) => {
    // Tìm nút Home Menu (Apps) trên Navbar của Website
    // Class .o_frontend_to_backend_apps_btn là class chuẩn của Odoo cho nút này
    const button = ev.target.closest(".o_frontend_to_backend_apps_btn");
    
    if (button) {
        // [ADD] Gỡ bỏ thuộc tính data-bs-toggle để Bootstrap không xử lý dropdown
        if (button.hasAttribute("data-bs-toggle")) {
            button.removeAttribute("data-bs-toggle");
        }

        // Ngăn chặn hành vi mặc định (mở dropdown Bootstrap)
        ev.preventDefault();
        ev.stopPropagation();
        ev.stopImmediatePropagation();

        // Chuyển hướng về Backend (/web)
        // Vì bạn đã cấu hình _loadDefaultApp trong backend, 
        // nên khi vào /web nó sẽ tự động mở Home Menu tùy chỉnh của bạn.
        window.location.href = "/web";
    }
}, true); // true = Capture phase (bắt sự kiện từ gốc xuống, trước khi đến target)

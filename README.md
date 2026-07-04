# Backend Launcher & App Manager - Odoo 18

Bộ giải pháp tùy biến giao diện Backend Odoo 18, bao gồm quản lý Theme theo mùa, hiệu ứng, và tùy chỉnh App Menu kéo thả hỗ trợ đa công ty.

Gồm 2 module chính:
1.  **backend_launcher**: Quản lý Theme, Season, Campaign, Hiệu ứng (Particles), và Home Menu tùy chỉnh.
2.  **add_app_manager**: Quản lý layout App Menu, sắp xếp ứng dụng (Drag & Drop), và tùy biến CSS Layout.

## ✨ Tính năng nổi bật

### 1. Backend Launcher
-   **Quản lý Mùa & Chiến dịch (Seasons & Campaigns):**
    -   Tạo Campaign với ngày bắt đầu/kết thúc.
    -   Gắn Season vào Campaign.
    -   Tự động kích hoạt Season dựa trên ngày hiện tại thông qua Cron job.
-   **Theme Configuration:**
    -   Tùy chỉnh màu sắc chi tiết: Navbar (Gradient), Sidebar (Gradient), Text Color, Button Colors, Search Input.
    -   **Bộ sưu tập màu theo mùa:** 4 template màu được phối sẵn (Spring - Fresh Mint, Summer - Ocean Blue, Autumn - Red Maple, Winter - Frozen Ice).
    -   Hỗ trợ ảnh nền (Background Image) cho Home Menu.
    -   **Trình biên tập CSS thông minh:**
        -   Hỗ trợ 3 chế độ: Thu gọn, Xem, Chỉnh sửa.
        -   Tự động sinh CSS từ cấu hình màu.
        -   **Reverse Parsing:** Khi sửa trực tiếp code CSS và lưu, hệ thống tự động cập nhật lại các field màu tương ứng.
-   **Hiệu ứng (Particle Effects):**
    -   Cấu hình hiệu ứng rơi (tuyết, lá, hoa...) cho từng Season.
-   **Tùy chỉnh Page Title & Favicon:**
    -   Tùy chỉnh tiêu đề trang (cạnh favicon) cho từng công ty.
    -   Tự động thay đổi favicon theo công ty.
-   **Home Menu Tùy chỉnh:**
    -   Giao diện Home Menu mới thay thế giao diện mặc định.
    -   Hỗ trợ ảnh nền và hiệu ứng động.
    -   Tự động chuyển hướng từ nút Home ở Website về Home Menu tùy chỉnh.

### 2. Add App Manager
-   **Quản lý App Menu (Company-based):**
    -   Cấu hình vị trí ứng dụng (Slots) được lưu theo từng Công ty.
    -   Đồng bộ hóa trải nghiệm cho tất cả nhân viên trong cùng một công ty.
-   **Drag & Drop Sắp xếp:**
    -   Kéo thả ứng dụng từ Sidebar vào các Slot.
    -   Hoán đổi vị trí giữa các Slot.
    -   Xóa ứng dụng khỏi Slot.
-   **Quản lý Layout Đa công ty (Multi-Layout Management):**
    -   Tạo các bản Layout (Tiêu đề, Số lượng Slot, CSS tùy chỉnh) và áp dụng cho một hoặc nhiều công ty.
    -   **Kích hoạt Layout:** Đảm bảo chỉ có một layout được kích hoạt cho mỗi công ty tại một thời điểm.
    -   **Base Layout:** Thiết lập layout mặc định cho công ty trên form `res.company`, được sử dụng khi không có layout nào khác được kích hoạt.
    -   **Template CSS có sẵn:** Cung cấp các mẫu giao diện (Xuân, Hạ, Thu, Đông) để tải nhanh và sử dụng.
    -   **Hỗ trợ SCSS:** Tải lên file `.scss` và hệ thống sẽ tự động biên dịch sang CSS.
    -   Tùy chỉnh linh hoạt số lượng Slot, màu tiêu đề, và ẩn/hiện tiêu đề trên Home Menu.

## 🔐 Phân quyền (Security)

### Backend Launcher
*   **Theme Season Admin:** Quản lý toàn bộ cấu hình Theme, Season, Campaign của công ty.
*   **Theme Season Manager:** Quản lý cao cấp, có quyền cấu hình global.
*   **Theme Season Designer:** Quyền thiết kế, chỉnh sửa CSS/Màu sắc.
*   **Theme Season Marketing:** Quyền quản lý Campaign/Season.

### Add App Manager
*   **App Manager Manager:** Quản lý cấu hình Layout, SCSS.
*   **App Manager Designer:** Có quyền sắp xếp (Drag & Drop) ứng dụng trên Home Menu.

---

## ⚙️ Logic Tự động (Cron Job)

```mermaid
graph TD
    Start[Cron Job chạy hàng ngày] --> CheckDate{Kiểm tra ngày}
    CheckDate -- Có Season phù hợp --> ActivateSeason[Kích hoạt Season]
    ActivateSeason --> ApplyTheme[Áp dụng Theme ưu tiên cao nhất]
    ActivateSeason --> ApplyParticles[Áp dụng Hiệu ứng]
    CheckDate -- Không có Season --> CheckBase{Có Base Theme?}
    CheckBase -- Có --> ActivateBase[Kích hoạt Base Theme]
    CheckBase -- Không --> Default[Giữ nguyên hiện tại]
```

**Auto Activate Season (Theme + Particle):**
1.  Chạy định kỳ hàng ngày.
2.  Kiểm tra ngày hiện tại so với `start_date` và `end_date` của các Campaign/Season.
3.  Nếu tìm thấy Season phù hợp:
    *   Kích hoạt Season.
    *   Áp dụng Theme (ưu tiên Priority cao nhất) và Particle Effects cho các công ty thuộc Season đó.
4.  Nếu không có Season:
    *   Fallback về **Base Theme** của công ty (nếu có).

---

## 🚀 Hướng dẫn sử dụng

### 1. Cấu hình Theme & Season (Backend Launcher)

```mermaid
graph TD
    A[Bắt đầu] --> B[1. Tạo Campaign]
    B --> C[2. Tạo Season]
    C --> D[3. Tạo Theme]
    D --> E{Cấu hình Theme}
    E --> F[Màu sắc / CSS]
    E --> G[Ảnh nền]
    F & G --> H[Gắn Theme vào Season]
    H --> I[4. Cấu hình Hiệu ứng]
    I --> J[Kích hoạt]
```

1.  **Tạo Campaign:** Vào *Theme Management > Campaigns*, tạo chiến dịch với ngày bắt đầu/kết thúc.
2.  **Tạo Season:** Vào *Theme Management > Seasons*, tạo mùa và gắn vào Campaign.
3.  **Tạo Theme:** Vào *Theme Management > Themes*.
    *   Chọn màu sắc cho Navbar, Sidebar, Buttons.
    *   Upload ảnh nền.
    *   Gắn Theme vào Season hoặc chọn là Base Theme.
4.  **Cấu hình Hiệu ứng:** Trong form Season, thêm các Particle (biểu tượng, tốc độ, số lượng).

### 2. Sắp xếp App Menu (Add App Manager)

```mermaid
graph LR
    A[Home Menu] --> B[Mở Sidebar]
    B --> C{Thao tác}
    C -- Kéo thả --> D[Thêm App vào Slot]
    C -- Di chuyển --> E[Đổi vị trí Slot]
    C -- Xóa --> F[Gỡ App khỏi Slot]
    D & E & F --> G[Tự động Lưu]
```

1.  Truy cập Home Menu (Click icon Apps).
2.  **Mở Sidebar:** Click nút "Tất cả App" hoặc nhấn Tab.
3.  **Kéo thả:**
    *   Kéo app từ Sidebar vào ô trống để thêm.
    *   Kéo app từ ô này sang ô khác để đổi chỗ.
4.  **Khôi phục:** Nút "Khôi phục" để điền tự động các app vào slot trống.

## 📂 Cấu trúc Module

```text
backend_launcher/
├── models/
│   ├── campaign.py           # Quản lý chiến dịch
│   ├── theme_season.py       # Quản lý mùa & logic kích hoạt
│   ├── theme_config.py       # Cấu hình Theme (Màu sắc, CSS)
│   ├── ir_http.py            # Inject dữ liệu vào session
│   └── res_company.py        # Mở rộng company
├── views/                  # Các file giao diện
│   └── res_company_views.xml # Thêm trường Page Title
├── static/src/
│   ├── js/
│   │   ├── theme_loader.js       # Tải CSS & Favicon động
│   │   ├── title_service.js      # Tùy chỉnh Page Title
│   │   ├── website_home_menu.js  # Redirect frontend
│   │   └── particle_effect.js    # Hiệu ứng rơi
│   └── webclient/
│       ├── home_menu/            # Giao diện Home Menu mới
│       └── navbar/               # Custom Navbar
└── __manifest__.py

add_app_manager/
├── models/                 # Logic backend
│   ├── add_app_manager.py    # Quản lý Slot ứng dụng
│   ├── add_customize.py      # Quản lý Layout (SCSS, Title)
│   └── res_company.py        # Thêm trường Base Layout
├── views/                  # Các file giao diện
│   ├── add_app_manager_views.xml
│   ├── add_customize_views.xml
│   └── res_company_views.xml # Thêm trường Base Layout
├── static/src/
│   └── webclient/
│       └── appsmenu/         # Logic Drag & Drop, Sidebar
└── __manifest__.py
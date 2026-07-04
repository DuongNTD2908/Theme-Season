/** @odoo-module */
import {
  Component,
  useState,
  onWillStart,
  onMounted,
  onWillUnmount,
} from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { _t } from "@web/core/l10n/translation";
import { Dropdown } from "@web/core/dropdown/dropdown";
import { session } from "@web/session";

// -------------------------------------------------------------------------
// AppsPanel: Component Logic (Data Provider)
// -------------------------------------------------------------------------
export class AppsPanel extends Component {
  setup() {
    this.menuService = useService("menu");
    this.orm = useService("orm");
    this.actionService = useService("action");
    this.notification = useService("notification");
    this.companyService = useService("company");

    this.state = useState({
      searchQuery: "",
      showFullList: false,
      slotCount: 6,
      layoutTitle: "",
      layoutTitleColor: "#FFFFFF",
      dragOverSlot: null,
      draggedSlotIndex: null,
      isDragging: false,
      sidebarApps: [],
      sidebarDragIndex: null,
      pinnedAppIds: [],
    });

    this.customConfigApps = [];
    this.searchInputRef = null;
    this.isManager = false;
    this.sidebarTimeout = null;

    onWillStart(async () => {
      try {
        this.isManager = await this.orm.call(
          "add.app.manager",
          "check_is_manager",
          []
        );
      } catch (e) {
        console.warn("Không thể kiểm tra quyền Manager, mặc định là false:", e);
        this.isManager = false;
      }

      // Fetch pinned apps
      try {
        this.state.pinnedAppIds = await this.orm.call("add.app.manager", "get_sidebar_pinned_apps", []);
      } catch (e) {
        console.warn("Failed to fetch pinned apps", e);
      }

      await Promise.all([this.fetchLayoutSettings(), this.fetchAppConfigs()]);
      await this.initSidebarApps();
    });

    onMounted(() => {
      this.handleKeyPress = this.onGlobalKeyPress.bind(this);
      document.addEventListener("keydown", this.handleKeyPress);

      document.body.classList.add("mk_hide_navbar_items");

      const styleId = "mk-unauthorized-app-style";
      if (!document.getElementById(styleId)) {
        const style = document.createElement("style");
        style.id = styleId;
        style.innerHTML = `
            .mk_app_unauthorized {
                opacity: 0.6;
                filter: grayscale(100%);
                cursor: not-allowed !important;
            }
          `;
        document.head.appendChild(style);
      }
    });

    onWillUnmount(() => {
      document.removeEventListener("keydown", this.handleKeyPress);

      document.body.classList.remove("mk_hide_navbar_items");
      clearTimeout(this.sidebarTimeout);
    });
  }

  async initSidebarApps() {
    let allApps = this.getAllCustomApps();
    const userId = session.uid || "default";
    const savedOrder = localStorage.getItem(`sidebar_order_${userId}`);
    let orderMap = new Map();

    if (savedOrder) {
      try {
        const orderIds = JSON.parse(savedOrder);
        orderMap = new Map(orderIds.map((id, index) => [id, index]));
      } catch (e) {
        console.error("Error parsing sidebar order", e);
      }
    }

    allApps.sort((a, b) => {
      // 1. Ưu tiên App đã ghim lên đầu
      const pinA = this.state.pinnedAppIds.includes(a.id);
      const pinB = this.state.pinnedAppIds.includes(b.id);
      if (pinA && !pinB) return -1;
      if (!pinA && pinB) return 1;

      // 2. Sắp xếp theo thứ tự đã lưu hoặc mặc định
      const indexA = orderMap.has(a.id) ? orderMap.get(a.id) : 999999;
      const indexB = orderMap.has(b.id) ? orderMap.get(b.id) : 999999;
      
      if (indexA !== indexB) return indexA - indexB;
      
      // 3. Fallback: A-Z
      return (a.label || "").localeCompare(b.label || "");
    });

    this.state.sidebarApps = allApps;
  }

  isSlotDraggable(slot) {
    return this.isManager && slot ? "true" : "false";
  }
  isSidebarAppDraggable() {
    return "true";
  }
  handleSlotDragStart(ev, slot, slotIndex) {
    if (this.isManager && slot) {
      this.onSlotDragStart(ev, slotIndex);
    }
  }
  handleAppDragStart(ev, app, index) {
    this.state.sidebarDragIndex = index;
    this.originalSidebarApps = [...this.state.sidebarApps];
    this.dropSuccess = false;
    this.onAppDragStart(ev, app);
  }

  onGlobalKeyPress(ev) {
    if (ev.key === "Escape") {
      if (this.state.searchQuery || this.state.showFullList) {
        this.clearSearch();
        this.state.showFullList = false;
        return;
      }

      if (this.props.close) {
        this.props.close();
      }
      return;
    }

    if (ev.key === "Tab") {
      if (ev.target.tagName !== "INPUT" && ev.target.tagName !== "TEXTAREA") {
        ev.preventDefault();
        this.state.showFullList = !this.state.showFullList;
        return;
      }
    }

    if (
      ev.target.tagName === "INPUT" ||
      ev.target.tagName === "TEXTAREA" ||
      ev.ctrlKey ||
      ev.metaKey ||
      ev.altKey ||
      ev.key === "Enter"
    ) {
      return;
    }

    const searchInput = document.querySelector(".mk_apps_search_input");
    if (searchInput && ev.key.length === 1) {
      searchInput.focus();
      if (!this.state.searchQuery) {
        this.state.searchQuery = ev.key;
        searchInput.value = ev.key;
        this.state.showFullList = true;
        ev.preventDefault();
      }
    }
  }

  async fetchLayoutSettings() {
    try {
      // NEW METHOD: Lấy từ session info theo current company
      const currentCompanyId = this.companyService.currentCompany.id;
      const companyData =
        session.user_companies.allowed_companies[currentCompanyId];

      if (companyData && companyData.layout_info) {
        this.state.slotCount = companyData.layout_info.slot_count || 30;
        this.state.layoutTitle = companyData.layout_info.title || "";
        this.state.layoutTitleColor =
          companyData.layout_info.title_color || "#FFFFFF";

        console.log(
          `[Layout] Loaded settings for Company ${currentCompanyId}:`,
          {
            title: this.state.layoutTitle,
            slotCount: this.state.slotCount,
          }
        );
      } else {
        // Fallback: Gọi API (OLD METHOD)
        const info = await this.orm.call(
          "add.customize",
          "get_active_layout_info",
          []
        );
        this.state.slotCount = info.slot_count || 30;
        this.state.layoutTitle = info.title || "";
        this.state.layoutTitleColor = info.title_color || "#FFFFFF";
      }
    } catch (e) {
      console.error("[Layout] Lỗi lấy Layout Info:", e);
      // Fallback to defaults
      this.state.slotCount = 30;
      this.state.layoutTitle = "OneBIZ SMART";
      this.state.layoutTitleColor = "#FFFFFF";
    }
  }

  async fetchAppConfigs() {
    try {
      const configs = await this.orm.call(
        "add.app.manager",
        "get_app_configs",
        []
      );
      this.customConfigApps = configs;
    } catch (error) {
      console.error("Error fetching app configs:", error);
      this.notification.add(_t("Failed to load App configuration."), {
        type: "danger",
      });
    }
  }

  getOrderedSlots() {
    const allApps = this.getAllCustomApps();
    const totalSlots = this.state.slotCount;
    const slots = Array(totalSlots).fill(null);
    const configs = Array.isArray(this.customConfigApps)
      ? this.customConfigApps
      : [];
    for (const config of configs) {
      const slotIndex = config.stt - 1;
      if (slotIndex >= 0 && slotIndex < totalSlots) {
        const targetMenuId = config.menu_id ? config.menu_id[0] : null;
        if (targetMenuId) {
          const matchingApp = allApps.find((app) => app.id === targetMenuId);
          if (matchingApp) {
            slots[slotIndex] = {
              ...matchingApp,
              label: config.name || matchingApp.label,
            };
          } else {
            slots[slotIndex] = {
              id: targetMenuId,
              label:
                config.name ||
                (config.menu_id ? config.menu_id[1] : "Restricted App"),
              isUnauthorized: true,
              webIconData: `/web/image?model=ir.ui.menu&field=web_icon_data&id=${targetMenuId}`,
              actionID: null,
              appID: null,
              xmlid: null,
            };
          }
        }
      }
    }
    return slots;
  }

  getAllCustomApps() {
    const apps = this.menuService.getApps();
    const isMobile = window.innerWidth <= 768 || 
                     ('ontouchstart' in window) || 
                     (navigator.maxTouchPoints > 0);
    
    return apps
      .filter((app) => {
        // Filter "Home" menu - only show on mobile
        if (app.xmlid === 'backend_launcher.menu_mobile_home') {
          return isMobile;
        }
        // Show all other apps
        return true;
      })
      .map((app) => ({
        ...app,
        label: app.name,
        isActive: this.menuService.getCurrentApp() === app,
      }));
  }

  getDisplayedApps() {
    const allApps = this.state.sidebarApps.length
      ? this.state.sidebarApps
      : this.getAllCustomApps();
    const query = this.state.searchQuery.toLowerCase().trim();
    if (!query) return allApps;
    return allApps.filter(
      (app) => app.label && app.label.toLowerCase().includes(query)
    );
  }

  onSearchInput(ev) {
    this.state.searchQuery = ev.target.value;
    if (this.state.searchQuery) this.state.showFullList = true;
  }

  clearSearch() {
    this.state.searchQuery = "";
  }

  async onRearrangeSlots() {
    if (!this.isManager) {
      return;
    }

    try {
      const currentCompanyId = this.companyService.currentCompany.id;
      const allConfigs = await this.orm.searchRead(
        "add.app.manager",
        [
          ["active", "=", true],
          ["company_id", "=", currentCompanyId],
        ],
        ["id", "stt", "menu_id", "name"],
        { order: "stt asc" }
      );
      const activeConfigs = allConfigs.filter(
        (c) => c.stt > 0 && c.stt <= this.state.slotCount
      );
      const hiddenConfigs = allConfigs.filter((c) => c.stt === -1);

      if (hiddenConfigs.length === 0) {
        return;
      }

      const emptySlots = [];
      for (let i = 1; i <= this.state.slotCount; i++) {
        if (!activeConfigs.some((c) => c.stt === i)) emptySlots.push(i);
      }

      if (emptySlots.length === 0) {
        this.notification.add(_t("No empty slots!"), { type: "info" });
        return;
      }

      const updatePromises = [];
      const fillCount = Math.min(emptySlots.length, hiddenConfigs.length);
      for (let i = 0; i < fillCount; i++) {
        updatePromises.push(
          this.orm.write("add.app.manager", [hiddenConfigs[i].id], {
            stt: emptySlots[i],
          })
        );
      }
      await Promise.all(updatePromises);
      await this.fetchAppConfigs();
      this.render();
    } catch (error) {
      console.error("Sort error:", error);
    }
  }

  resetSidebarOrder() {
    const userId = session.uid || "default";
    
    const pinnedIds = this.state.pinnedAppIds;
    let allApps = this.getAllCustomApps();
    
    // Map current positions to preserve pinned apps order
    const currentIndices = new Map();
    this.state.sidebarApps.forEach((app, index) => {
        currentIndices.set(app.id, index);
    });

    allApps.sort((a, b) => {
        const pinA = pinnedIds.includes(a.id);
        const pinB = pinnedIds.includes(b.id);

        if (pinA && !pinB) return -1;
        if (!pinA && pinB) return 1;

        if (pinA && pinB) {
            const idxA = currentIndices.has(a.id) ? currentIndices.get(a.id) : Number.MAX_SAFE_INTEGER;
            const idxB = currentIndices.has(b.id) ? currentIndices.get(b.id) : Number.MAX_SAFE_INTEGER;
            if (idxA !== idxB) return idxA - idxB;
        }

        return (a.label || "").localeCompare(b.label || "");
    });

    this.state.sidebarApps = allApps;
    
    // Save new order to localStorage
    const orderIds = allApps.map(app => app.id);
    localStorage.setItem(`sidebar_order_${userId}`, JSON.stringify(orderIds));

    this.notification.add(_t("Restored default order (A-Z)"), {
      type: "success",
    });
  }

  closeSidebar() {
    if (this.state.showFullList) {
      this.state.showFullList = false;
      clearTimeout(this.sidebarTimeout);
    }
  }

  toggleSidebar(ev) {
    if (ev) ev.stopPropagation();
    this.state.showFullList = !this.state.showFullList;
    clearTimeout(this.sidebarTimeout);
  }

  onSidebarMouseEnter() {
    clearTimeout(this.sidebarTimeout);
  }

  onSidebarMouseLeave() {
    if (this.state.isDragging) return;
    this.sidebarTimeout = setTimeout(() => {
      this.state.showFullList = false;
    }, 3000);
  }

  onAppDragStart(ev, app) {
    this.state.isDragging = true;
    ev.dataTransfer.setData("app_id", app.id);
    ev.dataTransfer.setData("app_name", app.label);
    ev.dataTransfer.effectAllowed = "copyMove";
  }

  onSlotDragStart(ev, slotIndex) {
    if (!this.isManager) return;
    this.state.isDragging = true;
    this.state.draggedSlotIndex = slotIndex;
    ev.dataTransfer.effectAllowed = "move";
    ev.dataTransfer.setData("text/plain", slotIndex);
    const slotElement = ev.currentTarget.closest(".my_grid_item_wrapper");
    if (slotElement) {
      setTimeout(() => slotElement.classList.add("mk_slot_dragging"), 0);
    }
  }

  _findClosestSlot(ev, gridElement) {
    const dropX = ev.clientX;
    const dropY = ev.clientY;

    let closestSlotIndex = -1;
    let minDistance = Infinity;

    const slotElements = gridElement.querySelectorAll(".my_grid_item_wrapper");
    slotElements.forEach((el) => {
      const index = parseInt(el.dataset.slotIndex, 10);
      if (isNaN(index)) return;

      const rect = el.getBoundingClientRect();
      const centerX = rect.left + rect.width / 2;
      const centerY = rect.top + rect.height / 2;
      const distance = Math.sqrt(
        Math.pow(dropX - centerX, 2) + Math.pow(dropY - centerY, 2)
      );

      if (distance < minDistance) {
        minDistance = distance;
        closestSlotIndex = index;
      }
    });

    return closestSlotIndex;
  }

  onGridDragOver(ev) {
    // This is called on the grid container
    ev.preventDefault();
    if (!this.isManager) return;

    const closestSlotIndex = this._findClosestSlot(ev, ev.currentTarget);

    if (
      closestSlotIndex !== -1 &&
      this.state.draggedSlotIndex !== closestSlotIndex
    ) {
      this.state.dragOverSlot = closestSlotIndex;
    } else {
      this.state.dragOverSlot = null;
    }
  }

  onGridDragLeave(ev) {
    // This is called on the grid container
    this.state.dragOverSlot = null;
  }

  onDragEnd(ev) {
    // Universal cleanup handler for drag operations.
    // This event fires after 'drop' or if the drag is cancelled.
    this.state.isDragging = false;
    this.state.draggedSlotIndex = null;
    this.state.dragOverSlot = null;

    // Revert sidebar order if drop was not successful (cancelled)
    if (
      this.state.sidebarDragIndex !== null &&
      !this.dropSuccess &&
      this.originalSidebarApps
    ) {
      this.state.sidebarApps = this.originalSidebarApps;
    }
    this.state.sidebarDragIndex = null;
    this.originalSidebarApps = null;

    document.querySelectorAll(".mk_slot_dragging").forEach((el) => {
      el.classList.remove("mk_slot_dragging");
    });
  }

  onSidebarDragOver(ev, targetIndex) {
    if (this.state.searchQuery) return; // Không sắp xếp khi đang tìm kiếm

    const sourceIndex = this.state.sidebarDragIndex;
    if (sourceIndex === null || sourceIndex === undefined) return;
    if (sourceIndex === targetIndex) return;

    // Live reordering: Swap items in state directly
    const apps = this.state.sidebarApps;
    const [movedItem] = apps.splice(sourceIndex, 1);
    apps.splice(targetIndex, 0, movedItem);

    // Update dragged index to match new position
    this.state.sidebarDragIndex = targetIndex;
  }

  async onTogglePin(ev, app) {
    ev.stopPropagation();
    ev.preventDefault();
    
    const isPinned = this.state.pinnedAppIds.includes(app.id);
    try {
        await this.orm.call("add.app.manager", "toggle_sidebar_pin", [app.id]);
        
        if (isPinned) {
            this.state.pinnedAppIds = this.state.pinnedAppIds.filter(id => id !== app.id);
        } else {
            this.state.pinnedAppIds.push(app.id);
        }
        
        await this.initSidebarApps();
    } catch (e) {
        console.error("Error toggling pin", e);
        let msg = e.data?.message || e.message || _t("Could not pin app.");
        this.notification.add(msg, { type: "danger" });
    }
  }

  async onSidebarDrop(ev) {
    if (this.state.searchQuery) return;
    this.dropSuccess = true;

    // Save order to localStorage
    const orderIds = this.state.sidebarApps.map((app) => app.id);
    const userId = session.uid || "default";
    localStorage.setItem(`sidebar_order_${userId}`, JSON.stringify(orderIds));

    // onDragEnd will handle cleanup
  }

  async onGridDrop(ev) {
    if (!this.isManager) return;

    const targetSlotIndex = this._findClosestSlot(ev, ev.currentTarget);

    if (targetSlotIndex === -1) {
      return; // No valid drop target found
    }

    const sourceSlotIndex = this.state.draggedSlotIndex;

    // CASE 1: Dragging from a slot (swap or move)
    if (sourceSlotIndex !== null) {
      if (sourceSlotIndex === targetSlotIndex) {
        return; // Dropped on the same slot
      }

      const sourceStt = sourceSlotIndex + 1;
      const targetStt = targetSlotIndex + 1;

      try {
        await this.orm.call("add.app.manager", "swap_app_positions", [
          sourceStt,
          targetStt,
        ]);
      } catch (e) {
        console.error("Lỗi đổi vị trí:", e);
        this.notification.add(_t("An error occurred while swapping positions."), {
          type: "danger",
        });
      } finally {
        await this.fetchAppConfigs();
        this.render();
      }
    }
    // CASE 2: Kéo từ Sidebar vào (Drag from Sidebar)
    else {
      const appId = parseInt(ev.dataTransfer.getData("app_id"), 10);
      const appName = ev.dataTransfer.getData("app_name");
      if (!appId) {
        return;
      }

      const targetStt = targetSlotIndex + 1;
      try {
        await this.orm.call("add.app.manager", "handle_sidebar_drop", [
          appId,
          targetStt,
          appName,
        ]);

        await this.fetchAppConfigs();
        this.render();

        const targetSlotElement = document.querySelector(
          `.my_custom_grid .my_grid_item_wrapper[data-slot-index="${targetSlotIndex}"] .mk_app_item_link`
        );
        if (targetSlotElement) {
          targetSlotElement.classList.add("mk_slot_drop_success");
          setTimeout(
            () => targetSlotElement.classList.remove("mk_slot_drop_success"),
            500
          );
        }
      } catch (error) {
        console.error("Lỗi kéo thả sidebar:", error);
        let msg = error.data?.message || _t("Processing error.");
        this.notification.add(msg, { type: "danger" });
      }
    }
  }

  async onRemoveSlot(ev, slotIndex) {
    if (!this.isManager) {
      return;
    }
    if (ev) {
      ev.stopPropagation();
      ev.preventDefault();
    }

    // Kiểm tra xem slot này có phải là slot rỗng custom không
    const slots = this.getOrderedSlots();

    const stt = slotIndex + 1;
    try {
      const existing = await this.orm.searchRead(
        "add.app.manager",
        [
          ["stt", "=", stt],
          ["active", "=", true],
        ],
        ["id", "menu_id"]
      );

      if (existing.length > 0) {
        // Nếu là app bình thường thì chỉ ẩn (stt = -1)
        await this.orm.write("add.app.manager", [existing[0].id], { stt: -1 });
      }

      await this.fetchAppConfigs();
      this.render();
    } catch (e) {
      console.error(e);
      this.notification.add(_t("An error occurred while deleting!"), { type: "danger" });
    }
  }

  async handleSlotClick(app, index) {
    if (app) {
      // [ADD] Chặn click nếu là App không có quyền truy cập
      if (app.isUnauthorized) {
        return;
      }

      // Khi một ứng dụng được chọn, chúng ta cần đóng AppsPanel.
      // Cách tốt nhất là gọi hàm `close` được truyền từ component cha (AppsMenu).
      // Việc mô phỏng một cú click vào body là một kỹ thuật không ổn định.
      if (app.isUnauthorized) {
        return;
      }
      this.menuService.selectMenu(app);
    } else if (index !== undefined) {
      if (!this.isManager) {
        return;
      }

      await this.actionService.doAction(
        {
          type: "ir.actions.act_window",
          res_model: "add.app.manager",
          views: [[false, "form"]],
          target: "new",
          name: _t("Slot Configuration") + " " + (index + 1),
          context: { default_stt: index + 1, default_active: true },
        },
        {
          // onClose is removed because the component is already destroyed
          // when the modal closes. The panel will refresh on next open via onWillStart.
        }
      );
    }
  }
  /**
   * Handles the click event to toggle the layout title visibility.
   */
  async onToggleTitle() {
    const newTitle = await this.orm.call("add.customize", "toggle_show_title", []);
    if (newTitle !== false) {
        this.state.layoutTitle = newTitle;
    }
  }
}
AppsPanel.template = "backend_launcher.AppsPanel";

// AppsMenu: Dropdown component for navbar apps button
export class AppsMenu extends Dropdown {
  setup() {
    super.setup();
    this.actionService = useService("action");
  }

  _onWillStart() {
    // Disabled to prevent default Dropdown initialization
  }

  /**
   * Detect if user is on mobile device
   * Uses both viewport width and touch capability detection
   */
  isMobile() {
    return window.innerWidth <= 768 || 
           ('ontouchstart' in window) || 
           (navigator.maxTouchPoints > 0);
  }

  handleClick(ev) {
    ev.stopPropagation();
    ev.preventDefault();

    const currentController = this.actionService.currentController;
    const isOnHomeMenu = currentController?.action?.tag === "backend_launcher.action_home_menu";

    // On mobile: Always force navigate to Home Menu with clear_breadcrumbs
    // This fixes the issue where 9-dot button doesn't work when inside an app
    if (this.isMobile()) {
      if (isOnHomeMenu) {
        return; // Already on Home Menu, do nothing
      }
      this.actionService.doAction("backend_launcher.action_home_menu", {
        clear_breadcrumbs: true,
      });
      return;
    }

    // Desktop behavior: Navigate to Home Menu
    if (isOnHomeMenu) {
      return;
    }
    this.actionService.doAction("backend_launcher.action_home_menu");
  }
}

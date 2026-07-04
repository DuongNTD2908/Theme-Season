/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { useService } from "@web/core/utils/hooks";

// Icon categories with icons
const ICON_CATEGORIES = [
    {
        title: "❄️ Winter / Christmas",
        icons: ["❄️", "⛄", "🌨️", "🎄", "🎅", "🎁", "🦌", "🔔", "⭐", "🌟", "✨", "💫"]
    },
    {
        title: "🌸 Spring / Flowers",
        icons: ["🌸", "🌺", "🌹", "🌷", "🌻", "🌼", "💐", "🦋", "🐝", "🐞", "🌿", "🍃"]
    },
    {
        title: "🍂 Autumn / Halloween",
        icons: ["🍂", "🍁", "🎃", "👻", "🦇", "🕷️", "🕸️", "🌙", "🎑", "🍄"]
    },
    {
        title: "☀️ Summer / Beach",
        icons: ["☀️", "🌊", "🏖️", "🌴", "🍦", "🍹", "🐚", "🦀", "🏄", "🌅"]
    },
    {
        title: "💕 Love / Valentine",
        icons: ["💕", "❤️", "💖", "💗", "💘", "💝", "💞", "💟", "🌹", "💋"]
    },
    {
        title: "🎉 Festival / Party",
        icons: ["🎉", "🎊", "🎈", "🎆", "🎇", "🪅", "🎶", "🎵", "🎤", "🎸"]
    },
    {
        title: "💰 Money / Lunar New Year",
        icons: ["💰", "💵", "💸", "🤑", "💲", "🧧", "🏮", "🎋", "🧨"]
    },
    {
        title: "🪻 Nature / Plants",
        icons: ["🪻", "🌳", "🪴", "🍀", "☘️", "🌱", "🐸", "🐢", "🦎"]
    },
    {
        title: "🚀 Space / Galaxy",
        icons: ["🚀", "🛸", "🌍", "🌕", "🪐", "🌌", "👽", "🤖", "🛰️", "🌠"]
    },
    {
        title: "🍕 Food / Snacks",
        icons: ["🍕", "🍔", "🍟", "🌮", "🍣", "🍜", "🍰", "🧁", "🍪", "🍫", "🍭", "🍬"]
    },
    {
        title: "ABC / Symbols",
        icons: ["A", "B", "C", "D", "E", "F", "$", "%", "@", "#", "★", "♦"]
    },
];

class IconPickerDialog extends Component {
    static template = "backend_launcher.IconPickerDialog";
    static components = { Dialog };
    static props = {
        close: Function,
        onSelect: Function,
    };

    setup() {
        this.categories = ICON_CATEGORIES;
    }

    selectIcon(icon) {
        this.props.onSelect(icon);
        this.props.close();
    }
}

// DON'T register IconPickerDialog to main_components - it's only used internally

export class IconPickerButton extends Component {
    static template = "backend_launcher.IconPickerButton";
    
    static props = {
        record: { type: Object, optional: true },
    };

    setup() {
        this.dialog = useService("dialog");
    }

    openIconPicker() {
        this.dialog.add(IconPickerDialog, {
            onSelect: (icon) => {
                // Update the symbol field value
                if (this.props.record) {
                    this.props.record.update({ symbol: icon });
                }
            },
        });
    }
}

registry.category("view_widgets").add("icon_picker_button", {
    component: IconPickerButton,
});

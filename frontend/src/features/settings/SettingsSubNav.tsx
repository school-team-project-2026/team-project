import {
    BiUser,
    BiBell,
    BiShield,
    BiPalette,
    BiUniversalAccess,
    BiHelpCircle,
} from "react-icons/bi";

const menuItems = [
    { id: "account", label: "アカウント", icon: BiUser },
    { id: "notifications", label: "通知", icon: BiBell },
    { id: "privacy", label: "プライバシー", icon: BiShield },
    { id: "display", label: "表示", icon: BiPalette },
    {
        id: "accessibility",
        label: "アクセシビリティ",
        icon: BiUniversalAccess,
    },
    { id: "support", label: "サポート", icon: BiHelpCircle },
] as const;

export type SettingsMenuId =
    (typeof menuItems)[number]["id"];

export const isSettingsMenuId = (
    menuId: string
): menuId is SettingsMenuId =>
    menuItems.some((item) => item.id === menuId);

interface SettingsSubNavProps {
    activeMenu: SettingsMenuId;
    onSelectMenu: (id: SettingsMenuId) => void;
}

export function SettingsSubNav({
    activeMenu,
    onSelectMenu,
}: SettingsSubNavProps) {
    return (
        <aside className="w-full min-w-0 shrink-0 rounded-2xl border border-zinc-200 bg-white p-2 sm:p-3 xl:w-56 dark:border-zinc-700 dark:bg-zinc-800">

            <p className="px-2 py-2 text-xs font-medium text-zinc-500 sm:px-3 dark:text-zinc-400">
                設定メニュー
            </p>

            <nav
                aria-label="設定メニュー"
                className="grid grid-cols-2 gap-1 sm:grid-cols-3 xl:grid-cols-1"
            >
                {menuItems.map((item) => {
                    const Icon = item.icon;

                    const isActive =
                        activeMenu === item.id;

                    return (
                        <button
                            key={item.id}
                            type="button"
                            aria-pressed={isActive}
                            onClick={() =>
                                onSelectMenu(item.id)
                            }
                            className={`flex min-h-11 w-full min-w-0 items-center justify-between gap-1 rounded-xl px-2 py-2 text-left text-xs transition-colors sm:px-3 sm:text-sm ${
                                isActive
                                    ? "bg-indigo-50 font-semibold text-indigo-600 dark:bg-indigo-950 dark:text-indigo-300"
                                    : "text-zinc-600 hover:bg-zinc-100 dark:text-zinc-300 dark:hover:bg-zinc-700"
                            }`}
                        >

                            <span className="flex min-w-0 items-center gap-2">

                                <Icon
                                    size={18}
                                    className="shrink-0"
                                />

                                <span className="min-w-0 [overflow-wrap:anywhere]">
                                    {item.label}
                                </span>

                            </span>

                            {isActive && (
                                <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-indigo-600 dark:bg-indigo-400" />
                            )}

                        </button>
                    );
                })}
            </nav>

        </aside>
    );
}
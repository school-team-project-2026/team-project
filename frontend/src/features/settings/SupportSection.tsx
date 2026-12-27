import {
    BiHelpCircle,
    BiErrorCircle,
    BiEditAlt,
    BiHistory,
    BiInfoCircle,
} from "react-icons/bi";

import { SettingsCard } from "./AccountSection";

const supportItems = [
    {
        id: "faq",
        title: "よくある質問（FAQ）",
        Icon: BiHelpCircle,
    },
    {
        id: "report",
        title: "不具合の報告",
        Icon: BiErrorCircle,
    },
    {
        id: "feedback",
        title: "機能改善の要望",
        Icon: BiEditAlt,
    },
    {
        id: "history",
        title: "お問い合わせ履歴",
        Icon: BiHistory,
    },
    {
        id: "version",
        title: "アプリのバージョン情報",
        Icon: BiInfoCircle,
    },
];

export function SupportSection() {
    return (
        <SettingsCard
            id="section-support"
            title="サポート"
            description="ヘルプとお問い合わせ"
        >
            {supportItems.map(({ id, title, Icon }) => (
                <div
                    key={id}
                    className="flex min-h-[60px] items-center gap-3 py-3"
                >
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-zinc-100 text-zinc-500 dark:bg-zinc-700 dark:text-zinc-300">
                        <Icon size={20} />
                    </div>

                    <div className="min-w-0 flex-1">
                        <p className="text-sm font-medium text-zinc-900 dark:text-zinc-100">
                            {title}
                        </p>
                    </div>

                    <span className="shrink-0 text-xs text-zinc-500 dark:text-zinc-400">
                        準備中
                    </span>
                </div>
            ))}
        </SettingsCard>
    );
}
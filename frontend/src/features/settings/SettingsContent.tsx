import { ProfileSummaryCard } from "./ProfileSummaryCard";
import {
    AccountSection,
    SettingsCard,
} from "./AccountSection";
import { DisplaySection } from "./DisplaySection";
import { DangerZoneCard } from "./DangerZoneCard";
import { SupportSection } from "./SupportSection";

import type { SettingsMenuId } from "./SettingsSubNav";

import type {
    UserSettings,
    EditModalType,
} from "./UserSettings";

interface SettingsContentProps {
    activeMenu: SettingsMenuId;
    settings: UserSettings;
    onOpenModal: (type: EditModalType) => void;
    onLogout: () => void;
}

export function SettingsContent({
    activeMenu,
    settings,
    onOpenModal,
    onLogout,
}: SettingsContentProps) {
    return (
        <div className="min-w-0 flex-1">
            {activeMenu === "account" && (
                <div className="space-y-6">
                    <ProfileSummaryCard />

                    <AccountSection
                        onLogout={onLogout}
                    />

                    <DangerZoneCard />
                </div>
            )}

            {activeMenu === "notifications" && (
                <SettingsCard
                    id="section-notifications"
                    title="通知"
                    description="通知の管理"
                >
                    <p className="py-4 text-sm text-zinc-500 dark:text-zinc-400">
                        通知設定は現在準備中です。
                    </p>
                </SettingsCard>
            )}

            {activeMenu === "privacy" && (
                <SettingsCard
                    id="section-privacy"
                    title="プライバシー"
                    description="公開範囲と安全性"
                >
                    <p className="py-4 text-sm text-zinc-500 dark:text-zinc-400">
                        プライバシー設定は現在準備中です。
                    </p>
                </SettingsCard>
            )}

            {activeMenu === "display" && (
                <DisplaySection
                    settings={settings}
                    onOpenModal={onOpenModal}
                />
            )}

            {activeMenu === "accessibility" && (
                <SettingsCard
                    id="section-accessibility"
                    title="アクセシビリティ"
                    description="操作性と読みやすさ"
                >
                    <p className="py-4 text-sm text-zinc-500 dark:text-zinc-400">
                        アクセシビリティ設定は現在準備中です。
                    </p>
                </SettingsCard>
            )}

            {activeMenu === "support" && (
                <SupportSection />
            )}
        </div>
    );
}
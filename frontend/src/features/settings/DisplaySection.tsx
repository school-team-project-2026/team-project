import {
    BiPalette,
    BiGlobe,
    BiFontSize,
} from "react-icons/bi";

import type {
    UserSettings,
    EditModalType,
} from "./UserSettings";

import {
    SettingsCard,
    SettingsLinkRow,
} from "./AccountSection";

export function DisplaySection({
    settings,
    onOpenModal,
}: {
    settings: UserSettings;
    onOpenModal: (modal: EditModalType) => void;
}) {
    return (
        <SettingsCard
            id="section-display"
            title="表示"
            description="アプリの見た目を設定します"
        >
            <SettingsLinkRow
                icon={BiPalette}
                title="テーマ"
                description="ライト・ダークモードの切り替え"
                value={settings.getThemeLabel()}
                onClick={() => onOpenModal("theme")}
            />

            <SettingsLinkRow
                icon={BiGlobe}
                title="表示言語"
                description="現在は日本語に対応しています"
                value="準備中"
            />

            <SettingsLinkRow
                icon={BiFontSize}
                title="文字サイズ"
                description="文字の大きさを変更"
                value="準備中"
            />
        </SettingsCard>
    );
}
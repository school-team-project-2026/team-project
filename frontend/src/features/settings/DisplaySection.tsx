// DisplaySection.tsx
import { BiPalette, BiGlobe, BiFontSize } from 'react-icons/bi';
import type { UserSettings, EditModalType } from './UserSettings';
import { SettingsCard, SettingsLinkRow } from './AccountSection';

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
      description="見た目と言語をカスタマイズ"
    >
      <SettingsLinkRow
        icon={BiPalette}
        title="テーマ"
        description="端末の設定に合わせます"
        value={settings.getThemeLabel()}
        onClick={() => onOpenModal('theme')}
      />
      <SettingsLinkRow
        icon={BiGlobe}
        title="表示言語"
        description="メニューと案内の言語"
        value={settings.data.display.language}
        onClick={() => onOpenModal('language')}
      />
      <SettingsLinkRow
        icon={BiFontSize}
        title="文字サイズ"
        description="読みやすい大きさを選択"
        value={settings.getFontSizeLabel()}
        onClick={() => onOpenModal('fontSize')}
      />
    </SettingsCard>
  );
}

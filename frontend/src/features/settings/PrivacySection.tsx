// PrivacySection.tsx
import { BiMessageDetail } from 'react-icons/bi';
import type { UserSettings, EditModalType } from './UserSettings';
import { SettingsCard, SettingsLinkRow } from './AccountSection';

export function PrivacySection({
  settings,
  onOpenModal,
}: {
  settings: UserSettings;
  onOpenModal: (modal: EditModalType) => void;
}) {
  
  return (
    <SettingsCard
      id="section-privacy"
      title="プライバシー"
      description="公開範囲と安全性"
    >

      <SettingsLinkRow
        icon={BiMessageDetail}
        title="メッセージの受信"
        description="フォロー中のユーザーからのみ"
        value={settings.getMessagePolicyLabel()}
        onClick={() => onOpenModal('messagePolicy')}
      />
      
    </SettingsCard>
  );
}

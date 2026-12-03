// PrivacySection.tsx
import { BiLockAlt, BiMessageDetail, BiUserX } from 'react-icons/bi';
import { UserSettings, EditModalType } from './UserSettings';
import { SettingsCard, SettingsToggleRow, SettingsLinkRow } from './AccountSection';

export function PrivacySection({
  settings,
  onTogglePrivate,
  onOpenModal,
}: {
  settings: UserSettings;
  onTogglePrivate: () => void;
  onOpenModal: (modal: EditModalType) => void;
}) {
  const { isPrivate, blockedUsers } = settings.data.privacy;
  return (
    <SettingsCard
      id="section-privacy"
      title="プライバシー"
      description="公開範囲と安全性"
    >
      <SettingsToggleRow
        icon={BiLockAlt}
        title="非公開アカウント"
        description="承認した人だけが投稿を閲覧できます"
        checked={isPrivate}
        onChange={onTogglePrivate}
      />
      <SettingsLinkRow
        icon={BiMessageDetail}
        title="メッセージの受信"
        description="フォロー中のユーザーからのみ"
        value={settings.getMessagePolicyLabel()}
        onClick={() => onOpenModal('messagePolicy')}
      />
      <SettingsLinkRow
        icon={BiUserX}
        title="ブロック中のユーザー"
        description="現在ブロックしているユーザー"
        value={`${blockedUsers.length}人`}
        onClick={() => onOpenModal('blockedUsers')}
      />
    </SettingsCard>
  );
}

// NotificationSection.tsx
import { BiHeart, BiUserPlus, BiMailSend } from 'react-icons/bi';
import { UserSettings, NotificationKey } from './UserSettings';
import { SettingsCard, SettingsToggleRow } from './AccountSection'; // ← ここからインポート

export function NotificationSection({
  settings,
  onToggle,
}: {
  settings: UserSettings;
  onToggle: (key: NotificationKey) => void;
}) {
  const { notifications } = settings.data;
  return (
    <SettingsCard
      id="section-notifications"
      title="通知"
      description="受け取りたい更新を選択"
    >
      <SettingsToggleRow
        icon={BiHeart}
        title="リアクション"
        description="いいね・コメント・シェア"
        checked={notifications.reactions}
        onChange={() => onToggle('reactions')}
      />
      <SettingsToggleRow
        icon={BiUserPlus}
        title="新しいフォロワー"
        description="フォローされたときに通知"
        checked={notifications.newFollowers}
        onChange={() => onToggle('newFollowers')}
      />
      <SettingsToggleRow
        icon={BiMailSend}
        title="メール通知"
        description="週1回のまとめを受け取る"
        checked={notifications.emailDigest}
        onChange={() => onToggle('emailDigest')}
      />
    </SettingsCard>
  );
}

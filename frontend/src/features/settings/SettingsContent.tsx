import { ProfileSummaryCard } from '@/features/settings/ProfileSummaryCard';
import { AccountSection } from '@/features/settings/AccountSection';
import { NotificationSection } from '@/features/settings/NotificationSection';
import { PrivacySection } from '@/features/settings/PrivacySection';
import { DisplaySection } from '@/features/settings/DisplaySection';
import { DangerZoneCard } from '@/features/settings/DangerZoneCard';
import { SupportSection } from '@/features/settings/SupportSection';

import type { SettingsMenuId } from './SettingsSubNav';
import type { UserSettings, EditModalType } from './UserSettings';

interface SettingsContentProps {
activeMenu: SettingsMenuId;
settings: UserSettings;
onOpenModal: (type: EditModalType) => void;
onToggleNotification: (
key: Parameters<UserSettings['toggleNotification']>[0]
) => void;
onLogout: () => void;
}

export function SettingsContent({
activeMenu,
settings,
onOpenModal,
onToggleNotification,
onLogout,
}: SettingsContentProps) {
  
  return (
    <div className="min-w-0 flex-1">
                {activeMenu === 'account' && (
                  <div className="space-y-6">
                    <ProfileSummaryCard
                      settings={settings}
                      onEdit={() => onOpenModal('profile')}
                    />

                     <AccountSection
                      settings={settings}
                       onOpenModal={onOpenModal}
                       onLogout={onLogout}
                    />

                     <DangerZoneCard
                      onConfirmClick={() => onOpenModal('deleteAccount')}
                    />
                  </div>
                )}

                {activeMenu === 'notifications' && (
                  <NotificationSection
                    settings={settings}
                    onToggle={onToggleNotification}
                  />
                )}

                {activeMenu === 'privacy' && (
                  <PrivacySection
                   settings={settings}
                   onOpenModal={onOpenModal}
                  />
                )}

                {activeMenu === 'display' && (
                  <DisplaySection
                   settings={settings}
                   onOpenModal={onOpenModal}
                  />
                )}

                {activeMenu === 'accessibility' && (
                  <div className="rounded-2xl border border-zinc-200 bg-white p-6">
                    <h2 className="text-lg font-bold text-zinc-900 ">
                     アクセシビリティ
                    </h2>
                      <p className="mt-2 text-sm text-zinc-500">
                        アクセシビリティ設定は準備中です。
                      </p>
                  </div>
                )}

                {activeMenu === 'support' && <SupportSection />}
              </div>
  );
}

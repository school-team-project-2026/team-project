'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Sidebar } from '@/components/sidebar/sidebar';
import { Header } from '@/components/header/header';
import { SettingsSubNav } from '@/features/settings/SettingsSubNav';
import { ProfileSummaryCard } from '@/features/settings/ProfileSummaryCard';
import { AccountSection } from '@/features/settings/AccountSection';
import { NotificationSection } from '@/features/settings/NotificationSection';
import { PrivacySection } from '@/features/settings/PrivacySection';
import { DisplaySection } from '@/features/settings/DisplaySection';
import { DangerZoneCard } from '@/features/settings/DangerZoneCard';
import { SettingsModal } from '@/features/settings/SettingsModal';
import { useUserSettings } from '@/features/settings/useUserSettings';

export default function SettingsPage() {
  const router = useRouter();
  const [activeMenu, setActiveMenu] = useState('account');
  const {
    settings,
    isSaving,
    saveError,
    activeModal,
    openModal,
    closeModal,
    applyChange,
    deleteAccount,
  } = useUserSettings();

  const handleSelectMenu = (menuId: string) => {
  setActiveMenu(menuId);
};

  return (
    <div className="flex h-dvh flex-col">
      <Header />

      <div className="flex flex-1 min-h-0">
        <Sidebar />

        <main className="min-w-0 flex-1 overflow-y-auto bg-zinc-50 px-6 py-8 dark:bg-zinc-900">
          <div className="mx-auto max-w-5xl space-y-6">
            {/* ヘッダータイトルと保存ステータス */}
            <div className="flex items-start justify-between gap-4">
              <div>
                <h1 className="text-2xl font-bold text-zinc-900 dark:text-zinc-100">
                  設定
                </h1>
                <p className="mt-1 text-sm text-zinc-500">
                  アカウントとHobbySNSの使い方を管理します。
                </p>
              </div>

              <span className="inline-flex items-center gap-1.5 rounded-full border border-zinc-200 bg-white px-3 py-1 text-xs font-medium text-zinc-600">
                <span
                  className={`h-2 w-2 rounded-full ${
                    saveError
                      ? 'bg-red-500'
                      : isSaving
                        ? 'animate-pulse bg-amber-500'
                        : 'bg-emerald-500'
                  }`}
                />
                {saveError
                  ? '保存失敗'
                  : isSaving
                    ? '保存中...'
                    : 'すべて保存済み'}
              </span>
            </div>

            {/* DB保存エラー発生時の通知バナー */}
            {saveError && (
              <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs font-medium text-red-600">
                {saveError}
              </div>
            )}

            {/* 2カラムコンテンツ */}
            <div className="flex flex-col gap-6 lg:flex-row lg:items-start">
              <SettingsSubNav
                activeMenu={activeMenu}
                onSelectMenu={handleSelectMenu}
              />

              <div className="min-w-0 flex-1">
                {activeMenu === 'account' && (
                  <div className="space-y-6">
                    <ProfileSummaryCard
                      settings={settings}
                      onEdit={() => openModal('profile')}
                    />

                     <AccountSection
                      settings={settings}
                      onOpenModal={openModal}
                    />

                     <DangerZoneCard
                      onConfirmClick={() => openModal('deleteAccount')}
                    />
                  </div>
                )}

                {activeMenu === 'notifications' && (
                  <NotificationSection
                    settings={settings}
                    onToggle={(key) =>
                    applyChange(settings.toggleNotification(key))
                    }
                  />
                )}

                {activeMenu === 'privacy' && (
                  <PrivacySection
                   settings={settings}
                   onTogglePrivate={() =>
                   applyChange(settings.togglePrivateAccount())
                   }
                   onOpenModal={openModal}
                  />
                )}

                {activeMenu === 'display' && (
                  <DisplaySection
                   settings={settings}
                   onOpenModal={openModal}
                  />
                )}

                {activeMenu === 'accessibility' && (
                  <div className="rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-700 dark:bg-zinc-800">
                    <h2 className="text-lg font-bold text-zinc-900 dark:text-zinc-100">
                     アクセシビリティ
                    </h2>
                      <p className="mt-2 text-sm text-zinc-500">
                        アクセシビリティ設定は準備中です。
                      </p>
                  </div>
                )}

                {activeMenu === 'support' && (
                  <div className="rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-700 dark:bg-zinc-800">
                    <h2 className="text-lg font-bold text-zinc-900 dark:text-zinc-100">
                      サポート
                    </h2>
                      <p className="mt-2 text-sm text-zinc-500">
                       サポート機能は準備中です。
                      </p>
                  </div>
                )}
              </div>
            </div>
          </div>
        </main>
      </div>

      {/* 編集モーダル */}
      <SettingsModal
        modalType={activeModal}
        settings={settings}
        onUpdate={applyChange}
        onDeleteAccount={async () => {
          const isDeleted = await deleteAccount();
          if (isDeleted) {
            alert('アカウントを削除しました。トップページへ移動します。');
            router.push('/');
          }
        }}
        onClose={closeModal}
      />
    </div>
  );
}

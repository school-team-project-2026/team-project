'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Sidebar } from '@/components/sidebar/sidebar';
import { Header } from '@/components/header/header';
import {SettingsSubNav, 
  isSettingsMenuId, 
  type SettingsMenuId, 
} from '@/features/settings/SettingsSubNav';
import { SettingsModal } from '@/features/settings/SettingsModal';
import { SettingsContent } from '@/features/settings/SettingsContent';
import { useUserSettings } from '@/features/settings/useUserSettings';
import AuthGuard from '@/features/auth/AuthGuard';



export default function SettingsPage() {
  const router = useRouter();

  // 【追加】ログアウト処理
  // 注意：現時点では画面遷移のみ。認証状態の解除処理は別途必要。
  const handleLogout = () => {
    router.push('/login');
  };

  // 【変更】activeMenu に Union 型を指定
  const [activeMenu, setActiveMenu] =
    useState<SettingsMenuId>('account');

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

  // 【変更】不正なメニューIDを状態に設定しない
  const handleSelectMenu = (menuId: string) => {
    if (isSettingsMenuId(menuId)) {
      setActiveMenu(menuId);
    }
  };


  return (
    <AuthGuard>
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
              <SettingsContent
                activeMenu={activeMenu}
                settings={settings}
                onOpenModal={openModal}
                onToggleNotification={(key) =>
                 applyChange(settings.toggleNotification(key))
                }
                onLogout={handleLogout}
              />

              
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
    </AuthGuard>
  );
}

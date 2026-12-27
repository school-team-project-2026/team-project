"use client";

import { useState } from "react";

import AppLayout from "@/components/layout/AppLayout";

import {
    SettingsSubNav,
    type SettingsMenuId,
} from "@/features/settings/SettingsSubNav";

import { SettingsModal } from "@/features/settings/SettingsModal";
import { SettingsContent } from "@/features/settings/SettingsContent";
import { useUserSettings } from "@/features/settings/useUserSettings";

import AuthGuard from "@/features/auth/AuthGuard";
import { useAuth } from "@/features/auth/AuthProvider";

function SettingsScreen() {
    const { logout, isLoading } = useAuth();

    const [activeMenu, setActiveMenu] =
        useState<SettingsMenuId>("account");

    const {
        settings,
        isSaving,
        saveError,
        activeModal,
        openModal,
        closeModal,
        applyChange,
    } = useUserSettings();

    const handleLogout = async () => {
        if (isLoading) return;

        await logout();
    };

    return (
        <>
            <AppLayout>

                <div className="mx-auto max-w-5xl space-y-4 sm:space-y-6">

                    <div>
                        <h1 className="text-xl font-bold text-zinc-900 sm:text-2xl dark:text-zinc-100">
                            設定
                        </h1>

                        <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
                            アカウントとHobbixの使い方を管理します。
                        </p>
                    </div>

                    {isSaving && (
                        <p
                            role="status"
                            className="text-sm text-zinc-500"
                        >
                            表示設定を保存しています...
                        </p>
                    )}

                    {saveError && (
                        <div
                            role="alert"
                            className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-600 dark:border-red-900 dark:bg-red-950 dark:text-red-400"
                        >
                            {saveError}
                        </div>
                    )}

                    <div className="flex min-w-0 flex-col gap-4 xl:flex-row xl:items-start xl:gap-6">

                        <SettingsSubNav
                            activeMenu={activeMenu}
                            onSelectMenu={setActiveMenu}
                        />

                        <SettingsContent
                            activeMenu={activeMenu}
                            settings={settings}
                            onOpenModal={openModal}
                            onLogout={handleLogout}
                        />

                    </div>

                </div>

            </AppLayout>

            <SettingsModal
                modalType={activeModal}
                settings={settings}
                isSaving={isSaving}
                onUpdate={applyChange}
                onClose={closeModal}
            />
        </>
    );
}

export default function SettingsPage() {
    return (
        <AuthGuard>
            <SettingsScreen />
        </AuthGuard>
    );
}
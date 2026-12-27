"use client";

import { useState } from "react";

import { Sidebar } from "@/components/sidebar/sidebar";
import { Header } from "@/components/header/header";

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
        <div className="flex h-dvh flex-col">
            <Header />

            <div className="flex min-h-0 flex-1">
                <Sidebar />

                <main className="min-w-0 flex-1 overflow-y-auto bg-zinc-50 px-6 py-8 dark:bg-zinc-900">
                    <div className="mx-auto max-w-5xl space-y-6">
                        <div>
                            <h1 className="text-2xl font-bold text-zinc-900 dark:text-zinc-100">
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

                        <div className="flex flex-col gap-6 lg:flex-row lg:items-start">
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
                </main>
            </div>

            <SettingsModal
                modalType={activeModal}
                settings={settings}
                isSaving={isSaving}
                onUpdate={applyChange}
                onClose={closeModal}
            />
        </div>
    );
}

export default function SettingsPage() {
    return (
        <AuthGuard>
            <SettingsScreen />
        </AuthGuard>
    );
}
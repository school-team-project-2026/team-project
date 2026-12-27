"use client";

import { useEffect, useState } from "react";

import { UserSettings } from "./UserSettings";

import type {
    UserSettingsData,
    EditModalType,
} from "./UserSettings";

const LOCAL_DISPLAY_KEY = "hobbysns_display_settings_v1";

const initialData: UserSettingsData = {
    name: "",
    username: "",
    email: "",
    isEmailVerified: false,
    passwordLastUpdated: "",
    bio: "",

    notifications: {
        reactions: false,
        newFollowers: false,
        emailDigest: false,
    },

    privacy: {
        isPrivate: false,
        messagePolicy: "following",
        blockedUsers: [],
    },

    display: {
        theme: "system",
        language: "日本語",
        fontSize: "standard",
    },
};

export function useUserSettings() {
    const [settings, setSettings] = useState<UserSettings>(
        () => new UserSettings(initialData)
    );

    const [isSaving, setIsSaving] = useState(false);

    const [saveError, setSaveError] =
        useState<string | null>(null);

    const [activeModal, setActiveModal] =
        useState<EditModalType>(null);

    // 保存済みの表示設定を読み込む
    useEffect(() => {
        try {
            const savedDisplay = window.localStorage.getItem(
                LOCAL_DISPLAY_KEY
            );

            if (savedDisplay) {
                // eslint-disable-next-line react-hooks/set-state-in-effect
                setSettings((current) =>
                    UserSettings.fromLocalStorage(
                        savedDisplay,
                        current.data
                    )
                );
            }
        } catch {
            // 読み込みに失敗した場合は初期設定を使用
        }
    }, []);

    // 表示設定の保存
    const applyChange = async (
        nextSettings: UserSettings
    ): Promise<void> => {
        if (isSaving) return;

        setSaveError(null);

        // テーマ以外の設定が変更されていないか確認
        const isUnsupportedDataChanged =
            JSON.stringify({
                ...settings.data,
                display: {
                    ...settings.data.display,
                    theme: null,
                },
            }) !==
            JSON.stringify({
                ...nextSettings.data,
                display: {
                    ...nextSettings.data.display,
                    theme: null,
                },
            });

        if (isUnsupportedDataChanged) {
            setSaveError(
                "この設定の変更機能は現在準備中です。"
            );

            return;
        }

        setIsSaving(true);

        try {
            window.localStorage.setItem(
                LOCAL_DISPLAY_KEY,
                JSON.stringify(nextSettings.data.display)
            );

            setSettings(nextSettings);

            // アプリ全体のテーマを更新
            window.dispatchEvent(
                new Event("display-settings-change")
            );
        } catch {
            setSaveError(
                "表示設定の保存に失敗しました。"
            );
        } finally {
            setIsSaving(false);
        }
    };

    // テーマ選択モーダルを表示
    const openModal = (modal: EditModalType) => {
        setSaveError(null);

        if (modal !== "theme") {
            setSaveError(
                "この機能は現在準備中です。"
            );

            return;
        }

        setActiveModal(modal);
    };

    // モーダルを閉じる
    const closeModal = () => {
        setActiveModal(null);
    };

    return {
        settings,
        isSaving,
        saveError,
        activeModal,
        openModal,
        closeModal,
        applyChange,
    };
}
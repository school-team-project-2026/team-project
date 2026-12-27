"use client";

import { useEffect } from "react";

export default function DisplayTheme() {
    useEffect(() => {
        const mediaQuery = window.matchMedia(
            "(prefers-color-scheme: dark)"
        );

        const applyTheme = () => {
            let theme = "system";

            try {
                const saved = window.localStorage.getItem(
                    "hobbysns_display_settings_v1"
                );

                if (saved) {
                    const parsed = JSON.parse(saved);

                    if (
                        parsed.theme === "light" ||
                        parsed.theme === "dark"
                    ) {
                        theme = parsed.theme;
                    }
                }
            } catch {
                // 読み込み失敗時は端末の設定を使用
            }

            const isDark =
                theme === "dark" ||
                (theme === "system" && mediaQuery.matches);

            document.documentElement.dataset.theme =
                isDark ? "dark" : "light";
        };

        applyTheme();

        mediaQuery.addEventListener("change", applyTheme);

        window.addEventListener("storage", applyTheme);

        window.addEventListener(
            "display-settings-change",
            applyTheme
        );

        return () => {
            mediaQuery.removeEventListener(
                "change",
                applyTheme
            );

            window.removeEventListener(
                "storage",
                applyTheme
            );

            window.removeEventListener(
                "display-settings-change",
                applyTheme
            );
        };
    }, []);

    return null;
}
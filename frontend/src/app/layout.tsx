import type { Metadata } from "next";

import { PostProvider } from "@/features/posts/PostProvider";
import { AuthProvider } from "@/features/auth/AuthProvider";
import DisplayTheme from "@/features/settings/DisplayTheme";

import "./globals.css";

export const metadata: Metadata = {
    title: "Team Project",
    description: "チーム制作プロジェクト",
};

export default function RootLayout({
    children,
}: Readonly<{
    children: React.ReactNode;
}>) {
    return (
        <html lang="ja">
            <body>
                <DisplayTheme />

                <AuthProvider>
                    <PostProvider>
                        {children}
                    </PostProvider>
                </AuthProvider>
            </body>
        </html>
    );
}
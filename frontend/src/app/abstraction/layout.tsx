import { Sidebar } from "@/components/sidebar/sidebar";
import { Header } from "@/components/header/header";
import AuthGuard from "@/features/auth/AuthGuard";
import type { ReactNode } from "react";

type LayoutProps = {
    children: ReactNode;
};

export default function AbstractionLayout({
    children,
}: LayoutProps) {
    return (
        <AuthGuard>
            <div className="flex h-dvh flex-col">
                <Header />

                <div className="flex flex-1 min-h-0">
                    <Sidebar />

                    <main className="min-w-0 flex-1 overflow-y-auto bg-zinc-50 px-6 py-8 dark:bg-zinc-900">
                        {children}
                    </main>
                </div>
            </div>
        </AuthGuard>
    );
}
import type { ReactNode } from "react";

import { Header } from "@/components/header/header";

import {
    Sidebar,
    MobileNav,
} from "@/components/sidebar/sidebar";

type AppLayoutProps = {
    children: ReactNode;
};

export default function AppLayout({
    children,
}: AppLayoutProps) {
    return (
        <div className="flex h-dvh min-w-0 flex-col">

            <Header />

            <div className="flex min-h-0 min-w-0 flex-1">

                <Sidebar />

                <main className="min-h-0 min-w-0 flex-1 overflow-y-auto bg-zinc-50 px-3 py-5 sm:px-6 sm:py-8 dark:bg-zinc-900">
                    {children}
                </main>

            </div>

            <MobileNav />

        </div>
    );
}
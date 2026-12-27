import type { ReactNode } from "react";

import AppLayout from "@/components/layout/AppLayout";
import AuthGuard from "@/features/auth/AuthGuard";

type LayoutProps = {
    children: ReactNode;
};

export default function AbstractionLayout({
    children,
}: LayoutProps) {
    return (
        <AuthGuard>
            <AppLayout>
                {children}
            </AppLayout>
        </AuthGuard>
    );
}
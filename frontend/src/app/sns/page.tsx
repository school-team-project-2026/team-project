import AppLayout from "@/components/layout/AppLayout";

import SnsFeed from "@/features/sns/SnsFeed";
import AuthGuard from "@/features/auth/AuthGuard";

export default function Sns_Home() {
    return (
        <AuthGuard>
            <AppLayout>

                <div className="mx-auto max-w-3xl space-y-4 sm:space-y-6">

                    <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
                        SNSホーム
                    </h1>

                    <SnsFeed />

                </div>

            </AppLayout>
        </AuthGuard>
    );
}
import { Suspense } from "react";

import AppLayout from "@/components/layout/AppLayout";

import WelcomeCard from "@/features/top/WelcomeCard";
import PostInput from "@/features/top/PostInput";
import RightSidebar from "@/features/top/RightSidebar";
import HomeTimeline from "@/features/top/HomeTimeline";

import AuthResultHandler from "@/features/auth/AuthResultHandler";
import AuthGuard from "@/features/auth/AuthGuard";

export default function Home() {
    return (
        <AuthGuard>
            <AppLayout>

                <Suspense fallback={null}>
                    <AuthResultHandler />
                </Suspense>

                <div className="mx-auto max-w-7xl">

                    <h1 className="mb-4 text-xl font-bold sm:mb-6 sm:text-2xl">
                        新しい「好き」を見つけよう！
                    </h1>

                    <div className="grid grid-cols-1 gap-4 xl:grid-cols-[minmax(0,2fr)_minmax(240px,1fr)] xl:gap-6">

                        <div className="min-w-0 space-y-4 sm:space-y-6">

                            <WelcomeCard />

                            <PostInput />

                            <section>
                                <h2 className="mb-4 text-lg font-semibold sm:text-xl">
                                    新着投稿
                                </h2>

                                <HomeTimeline />
                            </section>

                        </div>

                        <div className="min-w-0">
                            <RightSidebar />
                        </div>

                    </div>
                </div>

            </AppLayout>
        </AuthGuard>
    );
}
import { Sidebar } from '@/components/sidebar/sidebar';
import { Header } from '@/components/header/header';
import SnsFeed from "@/features/sns/SnsFeed";
import AuthGuard from '@/features/auth/AuthGuard';

export default function Sns_Home() {
  return (
    <AuthGuard>
      <div className="flex h-dvh flex-col">
        <Header />

        <div className="flex flex-1 min-h-0">
          <Sidebar />

          <main className="min-w-0 flex-1 overflow-y-auto bg-zinc-50 px-6 py-8 dark:bg-zinc-900">
            <div className="mx-auto max-w-3xl space-y-6">

              <h1 className="text-3xl font-semibold tracking-tight">
                SNSホーム
              </h1>

              <SnsFeed />

            </div>
          </main>
        </div>
      </div>
    </AuthGuard>
  );
}

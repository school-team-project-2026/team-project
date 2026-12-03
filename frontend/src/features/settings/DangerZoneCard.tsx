import { BiError } from 'react-icons/bi';

interface DangerZoneCardProps {
  onConfirmClick: () => void;
}

export function DangerZoneCard({ onConfirmClick }: DangerZoneCardProps) {
  return (
    <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-red-200 bg-red-50/60 p-5">
      <div className="flex items-center gap-3">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-red-100 text-red-600">
          <BiError size={20} />
        </div>
        <div>
          <h2 className="text-sm font-bold text-red-600">アカウントを削除</h2>
          <p className="text-xs text-red-500/80">
            投稿やつながりを含むデータが完全に削除されます。
          </p>
        </div>
      </div>

      <button
        type="button"
        onClick={onConfirmClick}
        className="rounded-xl border border-red-200 bg-white px-4 py-2 text-xs font-semibold text-red-600 transition-colors hover:bg-red-50"
      >
        確認する
      </button>
    </section>
  );
}

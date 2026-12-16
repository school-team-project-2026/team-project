import { BiEditAlt } from 'react-icons/bi';
import type { UserSettings } from './UserSettings';

interface ProfileSummaryCardProps {
  settings: UserSettings;
  onEdit: () => void;
}

export function ProfileSummaryCard({
  settings,
  onEdit,
}: ProfileSummaryCardProps) {
  const { name, username, email, bio } = settings.data;
  const completion = settings.getProfileCompletion();

  return (
    <section className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-zinc-200 bg-white p-5">
      <div className="flex items-center gap-4">
        <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-lg font-bold text-indigo-600">
          {name.slice(0, 1)}
        </div>

        <div>
          <h2 className="text-base font-bold text-zinc-900">{name}</h2>
          <p className="text-xs text-zinc-500">
            {username} ・ {email}
          </p>
          {bio && <p className="mt-1 text-xs text-zinc-600">{bio}</p>}
          <p className="mt-1 text-xs font-medium text-indigo-600">
            プロフィール完成度 {completion}%
          </p>
        </div>
      </div>

      <button
        type="button"
        onClick={onEdit}
        className="inline-flex items-center gap-1.5 rounded-xl border border-zinc-200 bg-white px-4 py-2 text-xs font-medium text-indigo-600 transition-colors hover:bg-indigo-50"
      >
        <BiEditAlt size={16} />
        編集
      </button>
    </section>
  );
}

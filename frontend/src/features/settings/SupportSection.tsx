
import {
  BiHelpCircle,
  BiErrorCircle,
  BiEditAlt,
  BiHistory,
  BiInfoCircle,
  BiChevronRight,
} from 'react-icons/bi';

const supportItems = [
  {
    id: 'faq',
    title: 'よくある質問（FAQ）',
    description: '質問と回答を確認',
    Icon: BiHelpCircle,
  },
  {
    id: 'report',
    title: '不具合の報告',
    description: 'アプリで起きた問題を報告',
    Icon: BiErrorCircle,
  },
  {
    id: 'feedback',
    title: '機能改善の要望',
    description: '新機能や改善のアイデアを送る',
    Icon: BiEditAlt,
  },
  {
    id: 'history',
    title: 'お問い合わせ履歴',
    description: '過去のお問い合わせを確認',
    Icon: BiHistory,
  },
  {
    id: 'version',
    title: 'アプリのバージョン情報',
    description: 'アプリのバージョンを確認',
    Icon: BiInfoCircle,
  },
];

export function SupportSection() {
  return (
    <section className="rounded-2xl border border-zinc-200 bg-white p-5 ">
      <div className="mb-3">
        <h2 className="text-lg font-bold text-zinc-900 ">
          サポート
        </h2>
        <p className="mt-1 text-xs text-zinc-500 ">
          ヘルプとお問い合わせ
        </p>
      </div>

      <div>
        {supportItems.map(({ id, title, description, Icon }) => (
          <div
            key={id}
            className="flex min-h-[60px] items-center gap-3 border-b border-zinc-200 py-3 last:border-b-0 "
          >
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-zinc-100 text-zinc-500 ">
              <Icon size={20} />
            </div>

            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold text-zinc-900 ">
                {title}
              </p>
              <p className="mt-1 text-xs text-zinc-500 ">
                {description}
              </p>
            </div>

            <BiChevronRight
              size={20}
              className="shrink-0 text-zinc-400"
            />
          </div>
        ))}
      </div>
    </section>
  );
}

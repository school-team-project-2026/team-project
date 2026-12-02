import { ReactNode } from 'react';
import { BiAt, BiEnvelope, BiKey, BiChevronRight } from 'react-icons/bi';
import { UserSettings, EditModalType } from './UserSettings';

// --- 共通UIパーツ（新規ファイルを作らずここに定義） ---
export function SettingsCard({
  id,
  title,
  description,
  children,
}: {
  id: string;
  title: string;
  description: string;
  children: ReactNode;
}) {
  return (
    <section
      id={id}
      className="scroll-mt-6 rounded-2xl border border-zinc-200 bg-white p-5"
    >
      <div className="mb-4">
        <h2 className="text-base font-bold text-zinc-900">{title}</h2>
        <p className="text-xs text-zinc-500">{description}</p>
      </div>
      <div className="divide-y divide-zinc-100">{children}</div>
    </section>
  );
}

export function SettingsLinkRow({
  icon: Icon,
  title,
  description,
  value,
  onClick,
}: {
  icon: React.ElementType;
  title: string;
  description: string;
  value: string;
  onClick?: () => void;
}) {
  return (
    <button
      type="button"
      disabled={!onClick}
      onClick={onClick}
      className="flex w-full items-center justify-between gap-3 py-3 text-left transition-colors first:pt-1 last:pb-1 hover:opacity-75 disabled:cursor-default disabled:hover:opacity-100"
    >
      <div className="flex items-center gap-3">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-zinc-100 text-zinc-600">
          <Icon size={18} />
        </div>
        <div>
          <p className="text-sm font-medium text-zinc-900">{title}</p>
          <p className="text-xs text-zinc-400">{description}</p>
        </div>
      </div>

      <span className="flex items-center gap-0.5 text-xs font-medium text-zinc-500">
        {value}
        {onClick && <BiChevronRight size={16} />}
      </span>
    </button>
  );
}

export function SettingsToggleRow({
  icon: Icon,
  title,
  description,
  checked,
  onChange,
}: {
  icon: React.ElementType;
  title: string;
  description: string;
  checked: boolean;
  onChange: () => void;
}) {
  return (
    <div className="flex items-center justify-between gap-3 py-3 first:pt-1 last:pb-1">
      <div className="flex items-center gap-3">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-zinc-100 text-zinc-600">
          <Icon size={18} />
        </div>
        <div>
          <p className="text-sm font-medium text-zinc-900">{title}</p>
          <p className="text-xs text-zinc-400">{description}</p>
        </div>
      </div>

      <button
        type="button"
        role="switch"
        aria-checked={checked}
        onClick={onChange}
        className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors ${
          checked ? 'bg-indigo-600' : 'bg-zinc-200'
        }`}
      >
        <span
          className={`inline-block h-5 w-5 transform rounded-full bg-white shadow transition-transform ${
            checked ? 'translate-x-5' : 'translate-x-0'
          }`}
        />
      </button>
    </div>
  );
}

// --- アカウントセクション本体 ---
export function AccountSection({
  settings,
  onOpenModal,
}: {
  settings: UserSettings;
  onOpenModal: (modal: EditModalType) => void;
}) {
  return (
    <SettingsCard
      id="section-account"
      title="アカウント"
      description="基本情報とログイン方法"
    >
      <SettingsLinkRow
        icon={BiAt}
        title="ユーザー名"
        description="プロフィールで表示されるID"
        value={settings.data.username}
        onClick={() => onOpenModal('username')}
      />
      <SettingsLinkRow
        icon={BiEnvelope}
        title="メールアドレス"
        description="ログインと重要なお知らせに使用"
        value={settings.getEmailStatusLabel()}
        onClick={() => onOpenModal('email')}
      />
      <SettingsLinkRow
        icon={BiKey}
        title="パスワード"
        description={`最終更新 : ${settings.data.passwordLastUpdated}`}
        value="変更"
        onClick={() => onOpenModal('password')}
      />
      <SettingsLinkRow //追加
        icon={BiEnvelope}
        title="メールアドレス"
        description={
          settings.data.isEmailVerified
            ? 'ログインと重要なお知らせに使用'
            : `${settings.data.email} に認証メールを送信済みです`
        }
        value={settings.getEmailStatusLabel()}
        onClick={() =>
          onOpenModal(settings.data.isEmailVerified ? 'email' : 'verifyEmail')
        }
      />

    </SettingsCard>
  );
}

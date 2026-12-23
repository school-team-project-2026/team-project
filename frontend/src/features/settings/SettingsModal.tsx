'use client';

import { useState, useEffect } from 'react';
import { BiX, BiCheck, BiErrorCircle, BiUserPlus } from 'react-icons/bi';
import {
  UserSettings,
  EditModalType,
  MessagePolicy,
  ThemeOption,
  FontSizeOption,
} from './UserSettings';

interface SettingsModalProps {
  modalType: EditModalType;
  settings: UserSettings;
  onUpdate: (nextSettings: UserSettings) => void;
  onDeleteAccount: () => Promise<void>;
  onClose: () => void;
}

const TITLES: Record<Exclude<EditModalType, null>, string> = {
  profile: 'プロフィール編集',
  username: 'ユーザー名の変更',
  email: 'メールアドレスの変更',
  verifyEmail: 'メールアドレスの認証',
  password: 'パスワードの変更',
  messagePolicy: 'メッセージの受信設定',
  blockedUsers: 'ブロック中のユーザー管理',
  theme: 'テーマの選択',
  language: '表示言語の選択',
  fontSize: '文字サイズの選択',
  deleteAccount: 'アカウント削除の確認',
};

const INPUT_CLASS =
  'w-full rounded-xl border border-zinc-300 bg-white px-3.5 py-2 text-sm focus:border-indigo-500 focus:outline-none dark:border-zinc-700 dark:bg-zinc-800';

const SELECT_CONFIGS = {
  messagePolicy: {
    getValue: (s: UserSettings) => s.data.privacy.messagePolicy,
    options: [
      { value: 'following', label: 'フォロー中のみ' },
      { value: 'everyone', label: 'すべてのユーザー' },
    ],
    apply: (s: UserSettings, v: string) =>
      s.updateMessagePolicy(v as MessagePolicy),
  },
  theme: {
    getValue: (s: UserSettings) => s.data.display.theme,
    options: [
      { value: 'system', label: 'システム（端末に合わせる）' },
      { value: 'light', label: 'ライト' },
      { value: 'dark', label: 'ダーク' },
    ],
    apply: (s: UserSettings, v: string) => s.updateTheme(v as ThemeOption),
  },
  language: {
    getValue: (s: UserSettings) => s.data.display.language,
    options: ['日本語', 'English', '한국어'].map((v) => ({
      value: v,
      label: v,
    })),
    apply: (s: UserSettings, v: string) => s.updateLanguage(v),
  },
  fontSize: {
    getValue: (s: UserSettings) => s.data.display.fontSize,
    options: [
      { value: 'small', label: '小' },
      { value: 'standard', label: '標準' },
      { value: 'large', label: '大' },
    ],
    apply: (s: UserSettings, v: string) =>
      s.updateFontSize(v as FontSizeOption),
  },
} as const;

export function SettingsModal(props: SettingsModalProps) {
  if (!props.modalType) return null;

  return (
    <SettingsModalContent
      key={props.modalType}
      {...props}
    />
  );
}

function SettingsModalContent({
  modalType,
  settings,
  onUpdate,
  onDeleteAccount,
  onClose,
}: SettingsModalProps) {
  const [inputs, setInputs] = useState<string[]>(() => {
    if (modalType === 'profile') {
      return [settings.data.name, settings.data.bio || '', ''];
    }

    if (modalType === 'username') {
      return [
        settings.data.username.replace(/^@/, ''),
        '',
        '',
      ];
    }

    if (modalType === 'email') {
      return [settings.data.email, '', ''];
    }

    return ['', '', ''];
  });

  const [error, setError] = useState('');

  useEffect(() => {
    if (!modalType) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [modalType, onClose]);

  if (!modalType) return null;

  const setField = (index: number, value: string) => {
    setError('');
    setInputs((prev) => prev.map((v, i) => (i === index ? value : v)));
  };

  const saveAndClose = (next: UserSettings) => {
    onUpdate(next);
    onClose();
  };

  const isSelectModal = modalType in SELECT_CONFIGS;
  const isDeleteModal = modalType === 'deleteAccount';

  return (
    <div
      onClick={onClose}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-xs"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        className="w-full max-w-md rounded-2xl border border-zinc-200 bg-white p-6 shadow-2xl dark:border-zinc-800 dark:bg-zinc-900"
      >
        <div className="mb-4 flex items-center justify-between border-b border-zinc-100 pb-3 dark:border-zinc-800">
          <h3 className="text-base font-bold text-zinc-900 dark:text-zinc-100">
            {TITLES[modalType]}
          </h3>
          <button
            type="button"
            onClick={onClose}
            aria-label="閉じる"
            className="rounded-lg p-1 text-zinc-400 hover:bg-zinc-100 dark:hover:bg-zinc-800"
          >
            <BiX size={22} />
          </button>
        </div>

        {error && (
          <div className="mb-4 flex items-center gap-2 rounded-xl bg-red-50 px-3 py-2 text-xs font-medium text-red-600 dark:bg-red-950/50 dark:text-red-400">
            <BiErrorCircle size={16} className="shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {isSelectModal && (
          <SelectOptionList
            config={SELECT_CONFIGS[modalType as keyof typeof SELECT_CONFIGS]}
            settings={settings}
            onSelect={(next) => saveAndClose(next)}
          />
        )}

        {modalType === 'blockedUsers' && (
          <div className="space-y-4">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (!inputs[0].trim()) return;
                onUpdate(settings.blockUser(inputs[0]));
                setField(0, '');
              }}
              className="flex gap-2"
            >
              <input
                type="text"
                value={inputs[0]}
                onChange={(e) => setField(0, e.target.value)}
                placeholder="@ユーザー名を追加..."
                className={INPUT_CLASS}
              />
              <button
                type="submit"
                className="inline-flex shrink-0 items-center gap-1 rounded-xl bg-zinc-900 px-3 py-2 text-xs font-medium text-white hover:bg-zinc-800 dark:bg-zinc-100 dark:text-zinc-900"
              >
                <BiUserPlus size={16} />
                追加
              </button>
            </form>

            <div className="max-h-52 space-y-2 overflow-y-auto">
              {settings.data.privacy.blockedUsers.map((user) => (
                <div
                  key={user}
                  className="flex items-center justify-between rounded-xl border border-zinc-200 px-3.5 py-2.5 text-sm dark:border-zinc-800"
                >
                  <span>{user}</span>
                  <button
                    type="button"
                    onClick={() => onUpdate(settings.unblockUser(user))}
                    className="rounded-lg border border-zinc-300 px-2.5 py-1 text-xs hover:bg-zinc-100 dark:border-zinc-700 dark:hover:bg-zinc-800"
                  >
                    解除
                  </button>
                </div>
              ))}
              {settings.data.privacy.blockedUsers.length === 0 && (
                <p className="py-6 text-center text-xs text-zinc-400">
                  ブロック中のユーザーはいません
                </p>
              )}
            </div>
          </div>
        )}
        {!isSelectModal && modalType !== 'blockedUsers' && (
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              if (modalType === 'profile') {
                if (!inputs[0].trim()) {
                  return setError('表示名を入力してください。');
                }
                saveAndClose(settings.updateProfile(inputs[0], inputs[1]));
              } else if (modalType === 'username') {
                if (!/^[a-zA-Z0-9_]{3,15}$/.test(inputs[0])) {
                  return setError(
                    '半角英数字と_（3〜15文字）で入力してください。'
                  );
                }
                saveAndClose(settings.updateUsername(inputs[0]));
              } else if (modalType === 'email') {
                if (!inputs[0].includes('@')) {
                  return setError('正しいメールアドレスを入力してください。');
                }
                saveAndClose(settings.updateEmail(inputs[0]));
              } else if (modalType === 'verifyEmail') {
                if (!/^\d{6}$/.test(inputs[0])) {
                  return setError('6桁の認証コードを入力してください（仮コード: 123456）。');
                }
                saveAndClose(settings.verifyEmail());
              } else if (modalType === 'password') {
                if (!inputs[0]) {
                  return setError('現在のパスワードを入力してください。');
                }
                if (inputs[1].length < 8) {
                  return setError('新しいパスワードは8文字以上にしてください。');
                }
                if (inputs[1] !== inputs[2]) {
                  return setError('確認用パスワードが一致しません。');
                }
                saveAndClose(settings.updatePassword());
              } else if (isDeleteModal) {
                await onDeleteAccount();
                onClose();
              }
            }}
            className="space-y-3.5"
          >
            {modalType === 'profile' && (
              <>
                <input
                  type="text"
                  maxLength={20}
                  value={inputs[0]}
                  onChange={(e) => setField(0, e.target.value)}
                  placeholder="表示名（20文字以内）"
                  className={INPUT_CLASS}
                />
                <textarea
                  rows={3}
                  maxLength={160}
                  value={inputs[1]}
                  onChange={(e) => setField(1, e.target.value)}
                  placeholder="自己紹介（入力すると完成度がUPします）"
                  className={INPUT_CLASS}
                />
              </>
            )}

            {modalType === 'username' && (
              <div className="flex items-center rounded-xl border border-zinc-300 bg-white px-3 dark:border-zinc-700 dark:bg-zinc-800">
                <span className="text-sm text-zinc-400">@</span>
                <input
                  type="text"
                  value={inputs[0]}
                  onChange={(e) => setField(0, e.target.value)}
                  placeholder="ユーザー名（半角英数字・_）"
                  className="w-full bg-transparent px-1.5 py-2 text-sm focus:outline-none"
                />
              </div>
            )}

            {modalType === 'email' && (
              <div className="space-y-2">
                <input
                  type="email"
                  value={inputs[0]}
                  onChange={(e) => setField(0, e.target.value)}
                  placeholder="example@email.com"
                  className={INPUT_CLASS}
                />
                <p className="text-xs text-zinc-400">
                  変更後は「未確認」となり、新しいアドレスへのメール認証が必要です。
                </p>
              </div>
            )}

            {modalType === 'verifyEmail' && (
              <div className="space-y-2.5">
                <p className="text-xs leading-relaxed text-zinc-600 dark:text-zinc-400">
                  <strong className="text-zinc-900 dark:text-zinc-200">
                    {settings.data.email}
                  </strong>{' '}
                  宛に送信された6桁の認証コードを入力してください（開発用テストは任意の6桁数字で完了します）。
                </p>
                <input
                  type="text"
                  maxLength={6}
                  value={inputs[0]}
                  onChange={(e) => setField(0, e.target.value)}
                  placeholder="123456"
                  className={INPUT_CLASS}
                />
              </div>
            )}

            {modalType === 'password' &&
              [
                '現在のパスワード',
                '新しいパスワード（8文字以上）',
                '新しいパスワード（確認用）',
              ].map((placeholder, idx) => (
                <input
                  key={placeholder}
                  type="password"
                  value={inputs[idx]}
                  onChange={(e) => setField(idx, e.target.value)}
                  placeholder={placeholder}
                  className={INPUT_CLASS}
                />
              ))}

            {isDeleteModal && (
              <>
                <p className="text-xs leading-relaxed text-red-600 dark:text-red-400">
                  アカウントを削除するとデータは復元できません。確認のため下に「削除する」と入力してください。
                </p>
                <input
                  type="text"
                  value={inputs[0]}
                  onChange={(e) => setField(0, e.target.value)}
                  placeholder="削除する"
                  className="w-full rounded-xl border border-red-200 bg-white px-3.5 py-2 text-sm dark:border-red-900 dark:bg-zinc-800"
                />
              </>
            )}

            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                onClick={onClose}
                className="rounded-xl px-4 py-2 text-xs font-medium text-zinc-600 hover:bg-zinc-100 dark:text-zinc-400 dark:hover:bg-zinc-800"
              >
                キャンセル
              </button>
              <button
                type="submit"
                disabled={isDeleteModal && inputs[0] !== '削除する'}
                className={`rounded-xl px-5 py-2 text-xs font-medium text-white disabled:opacity-40 ${
                  isDeleteModal
                    ? 'bg-red-600 hover:bg-red-700'
                    : 'bg-indigo-600 hover:bg-indigo-700'
                }`}
              >
                {isDeleteModal
                  ? 'アカウントを削除'
                  : modalType === 'verifyEmail'
                    ? '認証を完了する'
                    : '保存する'}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}

function SelectOptionList({
  config,
  settings,
  onSelect,
}: {
  config: (typeof SELECT_CONFIGS)[keyof typeof SELECT_CONFIGS];
  settings: UserSettings;
  onSelect: (next: UserSettings) => void;
}) {
  const current = config.getValue(settings);

  return (
    <div className="space-y-2">
      {config.options.map((opt) => {
        const isSelected = current === opt.value;
        return (
          <button
            key={opt.value}
            type="button"
            onClick={() => onSelect(config.apply(settings, opt.value))}
            className={`flex w-full items-center justify-between rounded-xl border p-3.5 text-sm transition-colors ${
              isSelected
                ? 'border-indigo-600 bg-indigo-50/60 font-semibold text-indigo-600 dark:bg-indigo-950/40 dark:text-indigo-400'
                : 'border-zinc-200 hover:bg-zinc-50 dark:border-zinc-800 dark:hover:bg-zinc-800/60'
            }`}
          >
            <span>{opt.label}</span>
            {isSelected && <BiCheck size={20} />}
          </button>
        );
      })}
    </div>
  );
}

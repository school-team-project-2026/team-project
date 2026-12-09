import { useEffect,useState } from 'react';
import { UserSettings } from './UserSettings';
import type {UserSettingsData, EditModalType } from './UserSettings';

// ローカル保存は端末固有の「表示設定（display）」のみに限定する
const LOCAL_DISPLAY_KEY = 'hobbysns_display_settings_v1';

// 仮のDB初期データ（将来的にはサーバー/APIから取得する）
const initialDbData: UserSettingsData = {
  name: 'あかり',
  username: '@akari_days',
  email: 'akari@example.jp',
  isEmailVerified: true,
  passwordLastUpdated: '3か月前',
  bio: '',
  notifications: {
    reactions: true,
    newFollowers: true,
    emailDigest: false,
  },
  privacy: {
    isPrivate: false,
    messagePolicy: 'following',
    blockedUsers: ['@spam_bot_01', '@unknown_user99'],
  },
  display: {
    theme: 'system',
    language: '日本語',
    fontSize: 'standard',
  },
};

  // TODO: 将来的にバックエンドAPI（PUT /api/users/me/settings 等）へ置き換える
// 【変更】仮実装では引数を使用しないため、引数を削除
async function saveSettingsToDatabase(): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, 400));

  // 失敗テストをする場合は下のコメントを外す
  // throw new Error('データベースへの保存に失敗しました');
}

// TODO: 将来的にバックエンドAPI（DELETE /api/users/me）へ置き換える
async function deleteUserAccountFromDatabase(): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, 500));
}

export function useUserSettings() {
  // サーバーとブラウザーの初期値を統一し、Hydrationエラーを防ぐ
  const [settings, setSettings] = useState<UserSettings>(
    () => new UserSettings(initialDbData),
  );

  // 【変更】初回表示後にlocalStorageから表示設定を読み込む
  // 初期値をサーバーと統一するため、読み込みはuseEffect内で行う
  useEffect(() => {
    try {
      const savedDisplay = window.localStorage.getItem(
        LOCAL_DISPLAY_KEY,
      );

      if (savedDisplay) {
        // 【変更】localStorageの読み込み後に状態を更新するため、
        // この行に限りreact-hooks/set-state-in-effectを抑制する
        // eslint-disable-next-line react-hooks/set-state-in-effect
        setSettings((currentSettings) =>
          UserSettings.fromLocalStorage(
            savedDisplay,
            currentSettings.data,
          ),
        );
      }
    } catch {
      // localStorageを読み込めない場合は初期設定を使用する
    }
  }, []);



  const [isSaving, setIsSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [activeModal, setActiveModal] = useState<EditModalType>(null);

  // ★ 指摘⑤・⑥対応：ローカル保存とDB保存の分離 ＋ 失敗時のロールバック＆エラー通知
  const applyChange = async (nextSettings: UserSettings) => {
    const prevSettings = settings;
    setIsSaving(true);
    setSaveError(null);
    setSettings(nextSettings);

    try {
      // 1. 表示設定（theme, language, fontSize）が変更された場合は localStorage に保存
      const isDisplayChanged =
        JSON.stringify(prevSettings.data.display) !==
        JSON.stringify(nextSettings.data.display);

      if (isDisplayChanged) {
        window.localStorage.setItem(
          LOCAL_DISPLAY_KEY,
          JSON.stringify(nextSettings.data.display)
        );
      }

      // 2. アカウント・通知・プライバシー設定が変更された場合は DB（API）に保存
      const isDbDataChanged =
        prevSettings.data.name !== nextSettings.data.name ||
        prevSettings.data.username !== nextSettings.data.username ||
        prevSettings.data.email !== nextSettings.data.email ||
        prevSettings.data.isEmailVerified !== nextSettings.data.isEmailVerified ||
        prevSettings.data.bio !== nextSettings.data.bio ||
        prevSettings.data.passwordLastUpdated !==
          nextSettings.data.passwordLastUpdated ||
        JSON.stringify(prevSettings.data.notifications) !==
          JSON.stringify(nextSettings.data.notifications) ||
        JSON.stringify(prevSettings.data.privacy) !==
          JSON.stringify(nextSettings.data.privacy);

      if (isDbDataChanged) {
        await saveSettingsToDatabase();
      }
    } catch (err) {
      // 保存失敗時は直前の状態にロールバックし、エラーメッセージをセット
      setSettings(prevSettings);
      setSaveError(
        err instanceof Error
          ? err.message
          : '設定の保存に失敗しました。通信状況を確認してください。'
      );
    } finally {
      setIsSaving(false);
    }
  };

  // ★ 指摘③対応：単なる設定リセットではなく、アカウント自体の削除処理
  const deleteAccount = async (): Promise<boolean> => {
    setIsSaving(true);
    setSaveError(null);
    try {
      // 1. DB上のユーザーアカウント・投稿・関連データを削除
      await deleteUserAccountFromDatabase();
      // 2. この端末に保存していたローカル設定やセッション情報も破棄
      window.localStorage.removeItem(LOCAL_DISPLAY_KEY);
      // TODO: 認証トークン/セッションの破棄処理（signOut等）をここに追加する
      return true;
    } catch (err) {
      setSaveError(
        err instanceof Error
          ? err.message
          : 'アカウントの削除に失敗しました。時間をおいて再度お試しください。'
      );
      return false;
    } finally {
      setIsSaving(false);
    }
  };

  return {
    settings,
    isSaving,
    saveError,
    activeModal,
    openModal: (modal: EditModalType) => setActiveModal(modal),
    closeModal: () => setActiveModal(null),
    applyChange,
    deleteAccount,
  };
}

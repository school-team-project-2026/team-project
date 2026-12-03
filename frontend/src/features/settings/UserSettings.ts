export type NotificationKey = 'reactions' | 'newFollowers' | 'emailDigest';
export type MessagePolicy = 'everyone' | 'following';
export type ThemeOption = 'system' | 'light' | 'dark';
export type FontSizeOption = 'small' | 'standard' | 'large';

export type EditModalType =
  | 'profile'
  | 'username'
  | 'email'
  | 'verifyEmail' // ★ 未確認メールの認証用モーダルを追加
  | 'password'
  | 'messagePolicy'
  | 'blockedUsers'
  | 'theme'
  | 'language'
  | 'fontSize'
  | 'deleteAccount'
  | null;

// ★ ローカル（ブラウザ）に保存する表示設定
export interface LocalDisplaySettings {
  theme: ThemeOption;
  language: string;
  fontSize: FontSizeOption;
}

// ★ データベース（サーバー）に保存するユーザー設定
export interface UserSettingsData {
  name: string;
  username: string;
  email: string;
  isEmailVerified: boolean;
  passwordLastUpdated: string;
  avatarUrl?: string;
  bio?: string;
  notifications: Record<NotificationKey, boolean>;
  privacy: {
    isPrivate: boolean;
    messagePolicy: MessagePolicy;
    blockedUsers: string[];
  };
  display: LocalDisplaySettings;
}

export class UserSettings {
  constructor(public readonly data: UserSettingsData) {}

  static fromLocalStorage(
    localJson: string | null,
    dbData: UserSettingsData
  ): UserSettings {
    if (!localJson) return new UserSettings(dbData);
    try {
      const parsedDisplay = JSON.parse(localJson) as Partial<LocalDisplaySettings>;
      return new UserSettings({
        ...dbData,
        display: { ...dbData.display, ...parsedDisplay },
      });
    } catch {
      return new UserSettings(dbData);
    }
  }

  getProfileCompletion(): number {
    let score = 40;
    if (this.data.name.trim()) score += 20;
    if (this.data.isEmailVerified) score += 20;
    if (this.data.avatarUrl) score += 10;
    if (this.data.bio && this.data.bio.trim()) score += 10;
    return Math.min(score, 100);
  }

  getEmailStatusLabel(): string {
    return this.data.isEmailVerified ? '確認済み' : '未確認（認証する）';
  }

  getMessagePolicyLabel(): string {
    return this.data.privacy.messagePolicy === 'following' ? 'フォロー中' : '全員';
  }

  getThemeLabel(): string {
    const map: Record<ThemeOption, string> = {
      system: 'システム',
      light: 'ライト',
      dark: 'ダーク',
    };
    return map[this.data.display.theme];
  }

  getFontSizeLabel(): string {
    const map: Record<FontSizeOption, string> = {
      small: '小',
      standard: '標準',
      large: '大',
    };
    return map[this.data.display.fontSize];
  }

  updateProfile(name: string, bio: string): UserSettings {
    // TODO: バックエンドAPI連携（PATCH /api/users/me/profile）でDBのプロフィール情報を更新する
    return new UserSettings({
      ...this.data,
      name: name.trim() || this.data.name,
      bio,
    });
  }

  updateUsername(username: string): UserSettings {
    // TODO: バックエンドAPI連携（PATCH /api/users/me/username）で重複チェックとDB更新を行う
    const cleaned = username.trim().replace(/^@+/, '');
    return new UserSettings({
      ...this.data,
      username: `@${cleaned}`,
    });
  }

  // ★ 指摘①対応：メール変更直後は「未確認（false）」にし、認証メール送信フローへ繋ぐ
  updateEmail(email: string): UserSettings {
    // TODO: バックエンドAPI連携（POST /api/auth/email/change-request）で仮メールアドレスをDBに保存し、認証メール（トークン付きURLまたは認証コード）を送信する
    return new UserSettings({
      ...this.data,
      email: email.trim(),
      isEmailVerified: false,
    });
  }

  // ★ メール認証完了後に呼び出すメソッド
  verifyEmail(): UserSettings {
    // TODO: バックエンドAPI連携（POST /api/auth/email/verify）でトークン/コードを検証し、DBの isEmailVerified を true に更新する
    return new UserSettings({
      ...this.data,
      isEmailVerified: true,
    });
  }

  // ★ 指摘②対応：バックエンドの認証基盤と連携する必要があることを明記
  updatePassword(): UserSettings {
    // TODO: バックエンドAPI連携（PUT /api/auth/password）で現在のパスワード検証・新パスワードのハッシュ化保存・DBの更新日時記録を行う必要がある
    return new UserSettings({
      ...this.data,
      passwordLastUpdated: 'たった今',
    });
  }

  toggleNotification(key: NotificationKey): UserSettings {
    // TODO: バックエンドAPI連携（PATCH /api/users/me/settings/notifications）でDBの通知設定を更新する
    return new UserSettings({
      ...this.data,
      notifications: {
        ...this.data.notifications,
        [key]: !this.data.notifications[key],
      },
    });
  }

  togglePrivateAccount(): UserSettings {
    // TODO: バックエンドAPI連携（PATCH /api/users/me/settings/privacy）でDBの公開設定を更新する
    return new UserSettings({
      ...this.data,
      privacy: {
        ...this.data.privacy,
        isPrivate: !this.data.privacy.isPrivate,
      },
    });
  }

  updateMessagePolicy(messagePolicy: MessagePolicy): UserSettings {
    // TODO: バックエンドAPI連携（PATCH /api/users/me/settings/privacy）でDBのメッセージ受信範囲を更新する
    return new UserSettings({
      ...this.data,
      privacy: { ...this.data.privacy, messagePolicy },
    });
  }

  blockUser(username: string): UserSettings {
    // TODO: バックエンドAPI連携（POST /api/users/me/blocks）でDBのブロックテーブルに追加する
    const formatted = username.trim().startsWith('@')
      ? username.trim()
      : `@${username.trim()}`;
    if (
      !formatted ||
      formatted === '@' ||
      this.data.privacy.blockedUsers.includes(formatted)
    ) {
      return this;
    }
    return new UserSettings({
      ...this.data,
      privacy: {
        ...this.data.privacy,
        blockedUsers: [...this.data.privacy.blockedUsers, formatted],
      },
    });
  }

  unblockUser(targetUser: string): UserSettings {
    // TODO: バックエンドAPI連携（DELETE /api/users/me/blocks/:username）でDBのブロックテーブルから削除する
    return new UserSettings({
      ...this.data,
      privacy: {
        ...this.data.privacy,
        blockedUsers: this.data.privacy.blockedUsers.filter(
          (u) => u !== targetUser
        ),
      },
    });
  }

  // 以下3つはローカル（ブラウザ）保存対象の表示設定
  updateTheme(theme: ThemeOption): UserSettings {
    return new UserSettings({
      ...this.data,
      display: { ...this.data.display, theme },
    });
  }

  updateLanguage(language: string): UserSettings {
    return new UserSettings({
      ...this.data,
      display: { ...this.data.display, language },
    });
  }

  updateFontSize(fontSize: FontSizeOption): UserSettings {
    return new UserSettings({
      ...this.data,
      display: { ...this.data.display, fontSize },
    });
  }
}

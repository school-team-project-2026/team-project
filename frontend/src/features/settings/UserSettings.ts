export type NotificationKey = 'reactions' | 'newFollowers' | 'emailDigest';
export type MessagePolicy = 'everyone' | 'following';
export type ThemeOption = 'system' | 'light' | 'dark';
export type FontSizeOption = 'small' | 'standard' | 'large';

export type EditModalType =
  | 'profile'
  | 'username'
  | 'email'
  | 'password'
  | 'messagePolicy'
  | 'blockedUsers'
  | 'theme'
  | 'language'
  | 'fontSize'
  | 'deleteAccount'
  | null;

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
  display: {
    theme: ThemeOption;
    language: string;
    fontSize: FontSizeOption;
  };
}

export class UserSettings {
  constructor(public readonly data: UserSettingsData) {}

  static fromJSON(json: string, fallback: UserSettingsData): UserSettings {
    try {
      const parsed = JSON.parse(json);
      return new UserSettings({ ...fallback, ...parsed });
    } catch {
      return new UserSettings(fallback);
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
    return this.data.isEmailVerified ? '確認済み' : '未確認';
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
    return new UserSettings({
      ...this.data,
      name: name.trim() || this.data.name,
      bio,
    });
  }

  updateUsername(username: string): UserSettings {
    const cleaned = username.trim().replace(/^@+/, '');
    return new UserSettings({
      ...this.data,
      username: `@${cleaned}`,
    });
  }

  updateEmail(email: string): UserSettings {
    return new UserSettings({
      ...this.data,
      email: email.trim(),
      isEmailVerified: true,
    });
  }

  updatePassword(): UserSettings {
    return new UserSettings({
      ...this.data,
      passwordLastUpdated: 'たった今',
    });
  }

  toggleNotification(key: NotificationKey): UserSettings {
    return new UserSettings({
      ...this.data,
      notifications: {
        ...this.data.notifications,
        [key]: !this.data.notifications[key],
      },
    });
  }

  togglePrivateAccount(): UserSettings {
    return new UserSettings({
      ...this.data,
      privacy: {
        ...this.data.privacy,
        isPrivate: !this.data.privacy.isPrivate,
      },
    });
  }

  updateMessagePolicy(messagePolicy: MessagePolicy): UserSettings {
    return new UserSettings({
      ...this.data,
      privacy: { ...this.data.privacy, messagePolicy },
    });
  }

  blockUser(username: string): UserSettings {
    const formatted = username.trim().startsWith('@')
      ? username.trim()
      : `@${username.trim()}`;
    if (!formatted || formatted === '@' || this.data.privacy.blockedUsers.includes(formatted)) {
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

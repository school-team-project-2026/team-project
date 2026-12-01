import { useState, useEffect } from 'react';
import {
  UserSettings,
  UserSettingsData,
  EditModalType,
} from './UserSettings';

const STORAGE_KEY = 'hobbysns_user_settings_v1';

const initialData: UserSettingsData = {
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

export function useUserSettings() {
  const [settings, setSettings] = useState(() => new UserSettings(initialData));
  const [isSaving, setIsSaving] = useState(false);
  const [activeModal, setActiveModal] = useState<EditModalType>(null);

  useEffect(() => {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) {
      setSettings(UserSettings.fromJSON(saved, initialData));
    }
  }, []);

  const applyChange = (nextSettings: UserSettings) => {
    setIsSaving(true);
    setSettings(nextSettings);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(nextSettings.data));
    setTimeout(() => setIsSaving(false), 500);
  };

  return {
    settings,
    isSaving,
    activeModal,
    openModal: (modal: EditModalType) => setActiveModal(modal),
    closeModal: () => setActiveModal(null),
    applyChange,
    resetAll: () => {
      localStorage.removeItem(STORAGE_KEY);
      setSettings(new UserSettings(initialData));
    },
  };
}

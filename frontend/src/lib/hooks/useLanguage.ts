import { create } from 'zustand';
import { persist } from 'zustand/middleware';

type Language = 'en' | 'fa';

interface LanguageState {
  language: Language;
  setLanguage: (lang: Language) => void;
  toggleLanguage: () => void;
}

export const useLanguageStore = create<LanguageState>()(
  persist(
    (set) => ({
      language: 'fa',
      setLanguage: (lang) => set({ language: lang }),
      toggleLanguage: () => set((state) => ({ language: state.language === 'fa' ? 'en' : 'fa' })),
    }),
    {
      name: 'language-storage',
    }
  )
);

export function useLanguage() {
  const { language, setLanguage, toggleLanguage } = useLanguageStore();

  return {
    language,
    setLanguage,
    toggleLanguage,
    isRTL: language === 'fa',
    direction: language === 'fa' ? 'rtl' : 'ltr',
  };
}

import { use } from 'react';
import { ThemeContext } from '@/context/ThemeContext';

export const useTheme = () => use(ThemeContext);

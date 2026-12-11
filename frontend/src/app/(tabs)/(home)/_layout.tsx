import { Stack } from 'expo-router';

import { useReducedMotion } from '@/hooks/useReducedMotion';
import { colors } from '@/theme';

export default function HomeLayout() {
  const reducedMotion = useReducedMotion();
  return (
    <Stack
      screenOptions={{
        headerShown: false,
        contentStyle: { backgroundColor: colors.background },
        animation: reducedMotion ? 'none' : 'default',
      }}
    />
  );
}

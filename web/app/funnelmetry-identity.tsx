import { createContext, useContext } from 'react';
import { STORAGE_USERINFO_KEY } from '@/utils/constants/index';

export type FunnelmetryIdentity = {
  integrated: boolean;
  role: string;
  uiOrigin?: string;
};

export const FunnelmetryIdentityContext = createContext<FunnelmetryIdentity | undefined>(undefined);

/** UI presentation only. The backend continues to authorize every API request. */
export function useFunnelmetryIdentity(): FunnelmetryIdentity {
  const identity = useContext(FunnelmetryIdentityContext);
  if (identity) return identity;
  // Standalone component consumers; the application provides runtime identity.
  let role = '';
  try {
    if (typeof window !== 'undefined') role = JSON.parse(localStorage.getItem(STORAGE_USERINFO_KEY) || '{}').role || '';
  } catch { /* no stored identity */ }
  return { integrated: process.env.NEXT_PUBLIC_FUNNELMETRY_IDENTITY === '1', role };
}

/** Only a missing integration endpoint permits the native standalone login. */
export async function discoverFunnelmetryActor(): Promise<{ id: string; role: string; uiOrigin?: string } | null> {
  const response = await fetch('/api/auth/funnelmetry/me', { credentials: 'same-origin', cache: 'no-store' });
  if (response.status === 404 && process.env.NEXT_PUBLIC_FUNNELMETRY_IDENTITY !== '1') return null;
  if (!response.ok) throw new Error('session_unavailable');
  const data = await response.json();
  if (typeof data?.actor?.id !== 'string' || !data.actor.id ||
      !['super_admin', 'analyst'].includes(data.actor.role)) throw new Error('invalid_actor');
  const actor = { id: data.actor.id, role: data.actor.role };
  // Use only server-configured origins from the authenticated session response.
  // Referrer/query parameters are not a source of trusted parent origins.
  if (typeof data.ui_origin === 'string' && data.ui_origin) {
    const origin = new URL(data.ui_origin);
    if (!['https:', 'http:'].includes(origin.protocol) || origin.origin !== data.ui_origin) {
      throw new Error('invalid_ui_origin');
    }
    return { ...actor, uiOrigin: origin.origin };
  }
  return actor;
}

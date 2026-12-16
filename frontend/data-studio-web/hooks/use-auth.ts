"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getAccessToken, getStoredUser, clearAuthSession } from "@/lib/api-client";
import { getMe, logout as apiLogout } from "@/services/auth-service";
import type { User } from "@/types/api";

export function useAuth(requireAuth = true) {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(() => getStoredUser<User>());
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    let active = true;
    async function verify() {
      const token = getAccessToken();
      if (!token) {
        if (active) {
          setUser(null);
          setLoading(false);
          if (requireAuth) router.replace("/login");
        }
        return;
      }
      try {
        const me = await getMe();
        if (active) {
          setUser(me);
          setLoading(false);
        }
      } catch {
        clearAuthSession();
        if (active) {
          setUser(null);
          setLoading(false);
          if (requireAuth) router.replace("/login");
        }
      }
    }
    verify();
    return () => {
      active = false;
    };
  }, [requireAuth, router]);

  const logout = async () => {
    await apiLogout();
    setUser(null);
    router.replace("/login");
  };

  return { user, loading, logout };
}

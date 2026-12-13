"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, getToken, setToken } from "../lib/api";

export default function Nav() {
  const router = useRouter();
  const [user, setUser] = useState(null);

  useEffect(() => {
    if (!getToken()) return;
    api("/api/auth/me")
      .then(setUser)
      .catch(() => setUser(null));
  }, []);

  function logout() {
    setToken(null);
    setUser(null);
    router.push("/login");
  }

  return (
    <div className="topbar">
      <Link href="/" className="brand">Bambu 访问管理</Link>
      <nav className="nav">
        <Link href="/persons">人员</Link>
        <Link href="/blacklist">黑名单</Link>
        <Link href="/attributions">任务归属</Link>
        <Link href="/audit">审计</Link>
      </nav>
      <div className="spacer" />
      {user ? (
        <>
          <span className="muted">
            {user.name}（{user.role}）
          </span>
          <button className="ghost small" onClick={logout}>退出</button>
        </>
      ) : (
        <Link href="/login">登录</Link>
      )}
    </div>
  );
}

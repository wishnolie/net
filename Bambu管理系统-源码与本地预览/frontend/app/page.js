"use client";

import { useEffect, useState } from "react";
import { api, getToken } from "../lib/api";

export default function Home() {
  const [health, setHealth] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!getToken()) {
      setError("尚未登录，请先登录后再访问受保护 API。");
      return;
    }
    api("/api/persons?limit=1")
      .then(() => setHealth({ status: "受保护 API 可访问" }))
      .catch((e) => setError(`受保护 API 访问失败：${e.message}`));
  }, []);

  return (
    <main className="container">
      <h1>人员与访问黑名单</h1>
      <p className="subtitle">需求手册 FR-04 / FR-05 / FR-06 / FR-19 的落地实现</p>

      <div className="note">
        本模块只拦截对本系统受保护 API 的访问，<strong>不等于禁止访问打印机</strong>。
        网络层阻断需要由路由器/防火墙 ACL 执行并做连通性验证，属于后续阶段。
      </div>

      <div className="card">
        <h2>验收路径</h2>
        <ol>
          <li>用初始管理员账号登录，在「人员」中新建人员并绑定当前来源 IP。</li>
          <li>在「黑名单」中按该 IP 拉黑，然后刷新任意受保护页面，应收到 403。</li>
          <li>解除拉黑后再次刷新，访问恢复。</li>
          <li>在「审计」中确认拉黑与解除均有操作者、时间、原因记录。</li>
        </ol>
      </div>

      {health && <div className="card"><span className="tag ok">正常</span> {health.status}</div>}
      {error && <div className="error">{error}</div>}
    </main>
  );
}

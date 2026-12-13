"use client";

import { useCallback, useEffect, useState } from "react";
import { api, getToken } from "../../lib/api";

export default function AuditPage() {
  const [logs, setLogs] = useState([]);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    if (!getToken()) return;
    try {
      setLogs(await api("/api/audit"));
      setError("");
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  return (
    <main className="container">
      <h1>审计记录</h1>
      <p className="subtitle">只增不改不删；普通操作人员无访问权限</p>
      {error && <div className="error">{error}</div>}
      <div className="card">
        <table>
          <thead>
            <tr><th>时间</th><th>操作</th><th>对象</th><th>操作者</th><th>来源 IP</th><th>原因 / 详情</th><th>结果</th></tr>
          </thead>
          <tbody>
            {logs.map((log) => (
              <tr key={log.id}>
                <td className="mono">{new Date(log.timestamp).toLocaleString()}</td>
                <td className="mono">{log.action}</td>
                <td className="mono">{log.object_type}:{log.object_id || "—"}</td>
                <td>{log.actor}{log.actor_role ? `（${log.actor_role}）` : ""}</td>
                <td className="mono">{log.source_ip || "—"}</td>
                <td className="muted">{log.reason || log.detail || "—"}</td>
                <td><span className={`tag ${log.result === "success" ? "ok" : "danger"}`}>{log.result}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
        {logs.length === 0 && <p className="muted">暂无数据</p>}
      </div>
    </main>
  );
}

"use client";

import { useCallback, useEffect, useState } from "react";
import { api, getToken } from "../../lib/api";

export default function BlacklistPage() {
  const [entries, setEntries] = useState([]);
  const [persons, setPersons] = useState([]);
  const [mode, setMode] = useState("person");
  const [personId, setPersonId] = useState("");
  const [ip, setIp] = useState("");
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    if (!getToken()) return;
    try {
      const [list, people] = await Promise.all([
        api("/api/blacklist?include_revoked=true"),
        api("/api/persons"),
      ]);
      setEntries(list);
      setPersons(people);
      setError("");
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  async function block(e) {
    e.preventDefault();
    setError("");
    setNotice("");
    try {
      const body = { reason };
      if (mode === "person") body.person_id = Number(personId);
      else body.ip = ip.trim();
      await api("/api/blacklist", { method: "POST", body });
      setReason("");
      setNotice("已拉黑；该来源 IP 访问受保护 API 将立即被拒绝");
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function revoke(id) {
    setError("");
    try {
      await api(`/api/blacklist/${id}/revoke`, { method: "POST" });
      setNotice("已解除拉黑");
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <main className="container">
      <h1>应用访问黑名单</h1>
      <p className="subtitle">拉黑后该来源 IP 访问受保护 API 返回 403</p>

      <div className="note">
        这里只拦截对本系统的访问，<strong>不会阻断客户端直连打印机</strong>。
        网络层 ACL 需在路由器/防火墙配置并通过连通性测试验证，不能以此处的状态代替。
      </div>

      {error && <div className="error">{error}</div>}
      {notice && <div className="card"><span className="tag ok">完成</span> {notice}</div>}

      <div className="card">
        <h2>新增拉黑</h2>
        <form onSubmit={block}>
          <div className="form-row">
            <label>方式
              <select value={mode} onChange={(e) => setMode(e.target.value)}>
                <option value="person">按人员（取其绑定 IP）</option>
                <option value="ip">直接输入 IP</option>
              </select>
            </label>
            {mode === "person" ? (
              <label>人员
                <select value={personId} onChange={(e) => setPersonId(e.target.value)} required>
                  <option value="">请选择</option>
                  {persons.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}{p.ip_binding ? `（${p.ip_binding}）` : "（未绑定 IP）"}</option>
                  ))}
                </select>
              </label>
            ) : (
              <label>IP 地址<input value={ip} onChange={(e) => setIp(e.target.value)} placeholder="127.0.0.1" required /></label>
            )}
            <label>原因<input value={reason} onChange={(e) => setReason(e.target.value)} placeholder="可选" /></label>
            <button type="submit" className="danger">拉黑</button>
          </div>
        </form>
      </div>

      <div className="card">
        <h2>黑名单记录</h2>
        <table>
          <thead>
            <tr><th>IP</th><th>关联人员</th><th>状态</th><th>原因</th><th>操作者 / 时间</th><th>操作</th></tr>
          </thead>
          <tbody>
            {entries.map((entry) => {
              const person = persons.find((p) => p.id === entry.person_id);
              return (
                <tr key={entry.id}>
                  <td className="mono">{entry.ip}</td>
                  <td>{person?.name || "—"}</td>
                  <td><span className={`tag ${entry.is_active ? "danger" : "ok"}`}>{entry.is_active ? "生效中" : "已解除"}</span></td>
                  <td>{entry.reason || "—"}</td>
                  <td className="muted">{entry.created_by || "—"} / {new Date(entry.created_at).toLocaleString()}</td>
                  <td>{entry.is_active && <button className="ghost small" onClick={() => revoke(entry.id)}>解除</button>}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {entries.length === 0 && <p className="muted">暂无数据</p>}
      </div>
    </main>
  );
}

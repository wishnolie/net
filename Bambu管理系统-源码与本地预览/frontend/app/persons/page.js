"use client";

import { useCallback, useEffect, useState } from "react";
import { api, getToken } from "../../lib/api";

const EMPTY = { name: "", employee_id: "", phone: "", email: "", role: "operator", password: "" };

export default function PersonsPage() {
  const [persons, setPersons] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [me, setMe] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const isAdmin = me?.role === "admin";

  const load = useCallback(async () => {
    if (!getToken()) return;
    try {
      const [list, current] = await Promise.all([
        api("/api/persons"),
        api("/api/auth/me"),
      ]);
      setPersons(list);
      setMe(current);
      setError("");
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  async function create(e) {
    e.preventDefault();
    setError("");
    setNotice("");
    try {
      await api("/api/persons", { method: "POST", body: form });
      setForm(EMPTY);
      setNotice("人员已创建");
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function bind(personId) {
    setError("");
    setNotice("");
    try {
      const res = await api(`/api/persons/${personId}/bind-current-ip`, { method: "POST" });
      setNotice(
        `已绑定来源 IP：${res.ip_binding}${res.trusted_proxy_used ? "（经可信代理解析）" : "（服务端直连地址）"}`
      );
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function deactivate(personId) {
    setError("");
    try {
      await api(`/api/persons/${personId}`, { method: "DELETE" });
      setNotice("人员已停用");
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <main className="container">
      <h1>人员档案</h1>
      <p className="subtitle">来源 IP 仅作为访问线索，不能替代账号认证</p>

      <div className="note">
        IP 会随 DHCP 变化，NAT 后多台设备可能共享同一地址，客户端也可能使用随机 MAC。
        涉及禁止打印等强制策略，必须由路由器/防火墙执行并验证。
      </div>

      {error && <div className="error">{error}</div>}
      {notice && <div className="card"><span className="tag ok">完成</span> {notice}</div>}

      {isAdmin && (
        <div className="card">
          <h2>新建人员</h2>
          <form onSubmit={create}>
            <div className="form-row">
              <label>姓名<input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required /></label>
              <label>工号/账号<input value={form.employee_id} onChange={(e) => setForm({ ...form, employee_id: e.target.value })} /></label>
              <label>角色
                <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
                  <option value="operator">打印操作人员</option>
                  <option value="viewer">墙面看板访客</option>
                  <option value="admin">系统管理员</option>
                </select>
              </label>
              <label>登录密码（可选）<input type="password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></label>
            </div>
            <div className="form-row">
              <label>电话<input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></label>
              <label>邮箱<input value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
              <button type="submit">创建</button>
            </div>
          </form>
        </div>
      )}

      <div className="card">
        <h2>人员列表</h2>
        <table>
          <thead>
            <tr><th>姓名</th><th>工号</th><th>角色</th><th>来源 IP 绑定</th><th>状态</th><th>操作</th></tr>
          </thead>
          <tbody>
            {persons.map((p) => (
              <tr key={p.id}>
                <td>{p.name}</td>
                <td className="mono">{p.employee_id || "—"}</td>
                <td>{p.role}</td>
                <td className="mono">{p.ip_binding || "未绑定"}</td>
                <td><span className={`tag ${p.is_active ? "ok" : "danger"}`}>{p.is_active ? "启用" : "停用"}</span></td>
                <td>
                  <button className="ghost small" onClick={() => bind(p.id)}>绑定当前 IP</button>{" "}
                  {isAdmin && p.is_active && (
                    <button className="danger small" onClick={() => deactivate(p.id)}>停用</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {persons.length === 0 && <p className="muted">暂无数据</p>}
      </div>
    </main>
  );
}

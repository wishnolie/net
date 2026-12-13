"use client";

import { useCallback, useEffect, useState } from "react";
import { api, getToken } from "../../lib/api";

export default function AttributionsPage() {
  const [records, setRecords] = useState([]);
  const [persons, setPersons] = useState([]);
  const [form, setForm] = useState({ external_task_ref: "", person_id: "", note: "" });
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    if (!getToken()) return;
    try {
      const [list, people] = await Promise.all([
        api("/api/attributions"),
        api("/api/persons"),
      ]);
      setRecords(list);
      setPersons(people);
      setError("");
    } catch (e) {
      setError(e.message);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setNotice("");
    try {
      await api("/api/attributions", {
        method: "POST",
        body: {
          external_task_ref: form.external_task_ref.trim(),
          person_id: Number(form.person_id),
          note: form.note || null,
        },
      });
      setForm({ external_task_ref: "", person_id: "", note: "" });
      setNotice("归属已登记");
      load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <main className="container">
      <h1>任务归属登记</h1>
      <p className="subtitle">人工登记 · 保留登记人与时间 · 不声称由 MQTT 事件自动识别发布人</p>

      <div className="note">
        打印机 MQTT 状态不包含任务提交端的电脑或手机 IP，系统无法从事件自动断定发布人。
        此处所有记录均为<strong>人工登记</strong>，并写入审计。
      </div>

      {error && <div className="error">{error}</div>}
      {notice && <div className="card"><span className="tag ok">完成</span> {notice}</div>}

      <div className="card">
        <h2>新增归属登记（人工）</h2>
        <form onSubmit={submit}>
          <div className="form-row">
            <label>外部任务引用<input value={form.external_task_ref} onChange={(e) => setForm({ ...form, external_task_ref: e.target.value })} placeholder="打印任务 ID / 单据号" required /></label>
            <label>归属人员
              <select value={form.person_id} onChange={(e) => setForm({ ...form, person_id: e.target.value })} required>
                <option value="">请选择</option>
                {persons.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
            </label>
            <button type="submit">登记</button>
          </div>
          <label>说明（可选）<input value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} /></label>
        </form>
      </div>

      <div className="card">
        <h2>登记记录</h2>
        <table>
          <thead><tr><th>任务引用</th><th>人员 ID</th><th>登记人</th><th>时间</th><th>方式</th><th>说明</th></tr></thead>
          <tbody>
            {records.map((r) => (
              <tr key={r.id}>
                <td className="mono">{r.external_task_ref}</td>
                <td>{r.person_id}</td>
                <td>{r.registrant}</td>
                <td className="mono">{new Date(r.registered_at).toLocaleString()}</td>
                <td><span className="tag warn">人工登记</span></td>
                <td className="muted">{r.note || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {records.length === 0 && <p className="muted">暂无数据</p>}
      </div>
    </main>
  );
}

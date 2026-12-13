"""端到端冒烟验收：登录 → 人员 → IP 绑定 → 拉黑 → 拒绝 → 解除 → 恢复 → 审计。

使用 X-Forwarded-For 模拟不同终端来源 IP（本地配置 TRUSTED_PROXIES=127.0.0.1）。
运行前请启动后端：python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
"""
import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"
ADMIN_IP = "10.0.0.1"
TARGET_IP = "10.0.0.88"

passed = 0


def call(method, path, body=None, token=None, source_ip=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if source_ip:
        headers["X-Forwarded-For"] = source_ip
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            raw = response.read().decode("utf-8")
            return response.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = raw
        return error.code, payload


def check(name, condition, detail=""):
    global passed
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {name}" + (f" | {detail}" if detail else ""))
    if not condition:
        sys.exit(1)
    passed += 1


def main():
    status, _ = call("GET", "/api/health")
    check("健康检查", status == 200)

    status, data = call(
        "POST",
        "/api/auth/login",
        {"username": "admin", "password": "Admin@123456"},
        source_ip=ADMIN_IP,
    )
    check("管理员登录", status == 200, str(data)[:100])
    admin_token = data["access_token"]

    status, me = call("GET", "/api/auth/me", token=admin_token, source_ip=ADMIN_IP)
    check("当前用户为管理员", status == 200 and me["role"] == "admin")

    status, person = call(
        "POST",
        "/api/persons",
        {
            "name": "验收测试人员",
            "employee_id": "smoke_001",
            "role": "operator",
            "password": "Test@123456",
        },
        token=admin_token,
        source_ip=ADMIN_IP,
    )
    check("创建人员", status == 201, str(person)[:120])
    person_id = person["id"]
    check("密码哈希不返回前端", "password_hash" not in person)

    status, bound = call(
        "POST",
        f"/api/persons/{person_id}/bind-current-ip",
        token=admin_token,
        source_ip=TARGET_IP,
    )
    check(
        "绑定当前来源 IP（可信代理解析）",
        status == 200
        and bound["ip_binding"] == TARGET_IP
        and bound["trusted_proxy_used"] is True,
        str(bound),
    )

    status, entry = call(
        "POST",
        "/api/blacklist",
        {"person_id": person_id, "reason": "验收测试拉黑"},
        token=admin_token,
        source_ip=ADMIN_IP,
    )
    check("按人员拉黑", status == 201 and entry["ip"] == TARGET_IP, str(entry))
    entry_id = entry["id"]

    status, blocked = call("GET", "/api/persons", token=admin_token, source_ip=TARGET_IP)
    check("黑名单 IP 访问受保护 API 被拒绝", status == 403, str(blocked))

    status, _ = call("GET", "/api/persons", token=admin_token, source_ip=ADMIN_IP)
    check("其他 IP 不受影响", status == 200)

    status, logs = call("GET", "/api/audit", token=admin_token, source_ip=ADMIN_IP)
    actions = [item["action"] for item in logs]
    check("拉黑写入审计", "blacklist.block" in actions)

    status, _ = call(
        "POST", f"/api/blacklist/{entry_id}/revoke", token=admin_token, source_ip=ADMIN_IP
    )
    check("解除拉黑", status == 200)

    status, _ = call("GET", "/api/persons", token=admin_token, source_ip=TARGET_IP)
    check("解除后访问恢复", status == 200)

    status, login = call(
        "POST",
        "/api/auth/login",
        {"username": "smoke_001", "password": "Test@123456"},
        source_ip=TARGET_IP,
    )
    check("人员账号可登录", status == 200)
    operator_token = login["access_token"]

    status, _ = call("GET", "/api/audit", token=operator_token, source_ip=TARGET_IP)
    check("操作人员无权读取审计", status == 403)

    status, attribution = call(
        "POST",
        "/api/attributions",
        {
            "external_task_ref": "TASK-SMOKE-001",
            "person_id": person_id,
            "note": "验收人工归属",
        },
        token=operator_token,
        source_ip=TARGET_IP,
    )
    check("任务归属人工登记", status == 201, str(attribution)[:100])

    status, logs = call("GET", "/api/audit", token=admin_token, source_ip=ADMIN_IP)
    actions = [item["action"] for item in logs]
    required = {
        "person.create",
        "person.bind_ip",
        "blacklist.block",
        "blacklist.revoke",
        "attribution.manual_register",
    }
    check("审计闭环完整", required.issubset(set(actions)), str(sorted(set(actions))))

    print(f"\n全部 {passed} 项验收通过。")


if __name__ == "__main__":
    main()

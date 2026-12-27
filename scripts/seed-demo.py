"""Seed realistic multi-province, multi-modal demo data into a running MSHD 2.0 instance.

Requires only Python 3.10+ standard library. Credentials are read from environment variables
(MSHD_ADMIN_PASSWORD, MSHD_PROVIDER_KEY) or CLI arguments -- no secrets are stored in this file.
"""
import argparse
from datetime import datetime, timedelta, timezone
import io
import json
import math
import os
import secrets
import struct
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import ProxyHandler, Request, build_opener
import wave
import zlib

_OPENER = build_opener(ProxyHandler({}))


def make_png(rgb=(13, 110, 97), accent=(230, 244, 241), width=320, height=180):
    """Build a crisp valid PNG preview image using only zlib + struct."""
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    rows = []
    for y in range(height):
        row = bytearray([0])
        in_band = 58 <= y <= 122
        for x in range(width):
            border = x < 8 or x >= width - 8 or y < 8 or y >= height - 8
            if border:
                r, g, b = accent
            elif in_band and 36 <= x <= width - 36:
                r = min(255, int(rgb[0] * 0.72 + accent[0] * 0.28))
                g = min(255, int(rgb[1] * 0.72 + accent[1] * 0.28))
                b = min(255, int(rgb[2] * 0.72 + accent[2] * 0.28))
            else:
                fade = y / max(1, height - 1)
                r = int(rgb[0] * (1 - 0.25 * fade))
                g = int(rgb[1] * (1 - 0.25 * fade))
                b = int(rgb[2] * (1 - 0.25 * fade))
            row.extend((r, g, b))
        rows.append(bytes(row))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b"")


def make_wav_chime(duration_sec=2.0, sample_rate=22050):
    """Generate a real playable 16-bit PCM WAV emergency alert chime (C5-E5-G5 arpeggio)."""
    total_samples = int(duration_sec * sample_rate)
    notes = [(0.0, 0.55, 523.25), (0.6, 1.15, 659.25), (1.2, 1.95, 783.99)]
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(total_samples):
            t = i / sample_rate
            amp = 0.0
            for start, end, freq in notes:
                if start <= t <= end:
                    local = t - start
                    span = end - start
                    env = min(1.0, local / 0.03) * min(1.0, (span - local) / 0.08)
                    amp += 0.35 * env * math.sin(2.0 * math.pi * freq * t)
            sample = max(-32767, min(32767, int(amp * 32767)))
            frames.extend(struct.pack("<h", sample))
        wf.writeframes(bytes(frames))
    return buf.getvalue()


def api_call(base, path, method="GET", payload=None, headers=None):
    h = dict(headers or {})
    data = None
    if payload is not None:
        h["Content-Type"] = "application/json"
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = Request(base.rstrip("/") + "/api/v1" + path, data=data, headers=h, method=method)
    try:
        with _OPENER.open(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except HTTPError as err:
        raw = err.read().decode("utf-8", errors="replace")
        try:
            return err.code, json.loads(raw)
        except json.JSONDecodeError:
            return err.code, {"message": raw}


def upload_media(base, headers, code, ext, mime, content, lon=None, lat=None, coord_src=None):
    boundary = "mshd-seed-" + secrets.token_hex(8)
    meta = {"business_code": code}
    if lon is not None and lat is not None and coord_src:
        meta["longitude"] = lon
        meta["latitude"] = lat
        meta["coordinate_source"] = coord_src
    meta_bytes = json.dumps(meta, ensure_ascii=False).encode("utf-8")
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="metadata"\r\n\r\n'.encode() + meta_bytes
        + f'\r\n--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{code}.{ext}"\r\n'
        f'Content-Type: {mime}\r\n\r\n'.encode()
        + content + f"\r\n--{boundary}--\r\n".encode()
    )
    req = Request(
        base.rstrip("/") + "/api/v1/media", data=body, method="POST",
        headers={**headers, "Content-Type": f"multipart/form-data; boundary={boundary}"}
    )
    try:
        with _OPENER.open(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8", errors="replace"))


def wait_batch(base, req_no, headers):
    for _ in range(45):
        st, body = api_call(base, f"/ingest/requests/{req_no}", headers=headers)
        if st != 202:
            return st, body
        time.sleep(0.25)
    raise RuntimeError(f"批次 {req_no} 超时未完成")


def pick_village(base, headers, prefix, fallback):
    qs = urlencode({"q": prefix, "level": "village", "limit": 10})
    st, res = api_call(base, f"/regions/search?{qs}", headers=headers)
    if st == 200:
        for item in res.get("data") or []:
            if len(item.get("code", "")) == 12:
                return item["code"]
    return fallback


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8088", help="MSHD 服务基址")
    parser.add_argument("--admin-user", default=os.environ.get("MSHD_ADMIN_USERNAME", "course-admin"))
    parser.add_argument("--admin-password", default=os.environ.get("MSHD_ADMIN_PASSWORD", ""))
    parser.add_argument("--provider-key", default=os.environ.get("MSHD_PROVIDER_KEY", ""))
    parser.add_argument("--demo-password", default="DemoRolePass2026!", help="演示角色账户密码（至少 12 位）")
    args = parser.parse_args()

    if not args.admin_password or not args.provider_key:
        raise SystemExit("请通过环境变量 MSHD_ADMIN_PASSWORD / MSHD_PROVIDER_KEY 或命令行参数提供凭据。")

    st, health = api_call(args.base, "/health")
    if st != 200:
        raise SystemExit(f"服务不可用 ({st}): {health}")

    st, login_body = api_call(args.base, "/auth/login", "POST", {
        "username": args.admin_user, "password": args.admin_password
    })
    if st != 200:
        raise SystemExit(f"管理员登录失败 ({st}): {login_body}")
    admin = {"Authorization": "Bearer " + login_body["data"]["token"]}
    provider = {"X-MSHD-Key": args.provider_key}

    sc_code = pick_village(args.base, admin, "513221", "513221100201")
    gs_code = pick_village(args.base, admin, "622927", "632626100201")
    bj_code = pick_village(args.base, admin, "110108", "110101001001")
    yn_code = pick_village(args.base, admin, "532924", "513221100201")
    xj_code = pick_village(args.base, admin, "652926", "632626100201")
    he_code = pick_village(args.base, admin, "130203", "110101001001")
    sn_code = pick_village(args.base, admin, "610113", "632626200206")
    xz_code = pick_village(args.base, admin, "540223", "632626100201")

    qh1 = "63262620020620210522020400"
    qh2 = "63262610020120210522020400"
    sc1 = sc_code + "20220905125218"
    gs1 = gs_code + "20231218235930"
    bj1 = bj_code + "20240310083000"
    yn1 = yn_code + "20210521214834"
    xj1 = xj_code + "20240123020905"
    he1 = he_code + "20200712063825"
    sn1 = sn_code + "20250415142000"
    xz1 = xz_code + "20250107090516"

    tz = timezone(timedelta(hours=8))
    now_dt = datetime.now(tz)
    d6 = (now_dt - timedelta(days=6, hours=3)).isoformat(timespec="seconds")
    d5 = (now_dt - timedelta(days=5, hours=2)).isoformat(timespec="seconds")
    d4 = (now_dt - timedelta(days=4, hours=4)).isoformat(timespec="seconds")
    d3 = (now_dt - timedelta(days=3, hours=1)).isoformat(timespec="seconds")
    d2 = (now_dt - timedelta(days=2, hours=2)).isoformat(timespec="seconds")
    d1 = (now_dt - timedelta(days=1, hours=3)).isoformat(timespec="seconds")
    h6 = (now_dt - timedelta(hours=6)).isoformat(timespec="seconds")
    h2 = (now_dt - timedelta(hours=2)).isoformat(timespec="seconds")
    h1 = (now_dt - timedelta(hours=1)).isoformat(timespec="seconds")
    d45 = (now_dt - timedelta(days=45)).isoformat(timespec="seconds")

    tag = now_dt.strftime("%Y%m%d%H%M%S")
    batch_no = f"DEMO-SEED-{tag}"
    items = [
        # 6–4 天前：多省震情（震级/烈度/震源深度 -> MAX_AVG）与早期房屋/次生灾情
        {"line_no": 1, "business_code": qh1 + "1010302001", "description": "500平方米", "observed_at": d6},
        {"line_no": 2, "business_code": qh2 + "1000302001", "description": "320平方米", "observed_at": d6},
        {"line_no": 3, "business_code": qh1 + "1010101003", "description": "7.4级", "observed_at": d5},
        {"line_no": 4, "business_code": gs1 + "1000101003", "description": "6.2M", "observed_at": d5},
        {"line_no": 5, "business_code": sc1 + "1010101003", "description": "6.8级", "observed_at": d5},
        {"line_no": 6, "business_code": yn1 + "1200101003", "description": "6.4级", "observed_at": d4},
        {"line_no": 7, "business_code": xj1 + "1000101003", "description": "7.1M", "observed_at": d4},
        {"line_no": 8, "business_code": xz1 + "1010101004", "description": "10千米", "observed_at": d4},
        {"line_no": 9, "business_code": sc1 + "1200101004", "description": "16公里", "observed_at": d4},
        {"line_no": 10, "business_code": qh1 + "1010101005", "description": "9度", "observed_at": d4},
        {"line_no": 11, "business_code": gs1 + "1000101005", "description": "8度", "observed_at": d4},
        # 3–2 天前：人员伤亡、房屋破坏、生命线工程、次生灾害跨来源汇聚
        {"line_no": 12, "business_code": qh1 + "1010203001", "description": "12人", "observed_at": d3},
        {"line_no": 13, "business_code": sc1 + "1000202001", "description": "48人", "observed_at": d3},
        {"line_no": 14, "business_code": gs1 + "1800202001", "description": "35人", "observed_at": d3},
        {"line_no": 15, "business_code": yn1 + "1010301001", "description": "1200平方米", "observed_at": d3},
        {"line_no": 16, "business_code": xj1 + "1000303002", "description": "860平方米", "observed_at": d3},
        {"line_no": 17, "business_code": qh1 + "1010203002", "description": "严重", "observed_at": d2},
        {"line_no": 18, "business_code": gs1 + "2010203002", "description": "中等", "observed_at": d2},
        {"line_no": 19, "business_code": yn1 + "2020301003", "description": "轻微", "observed_at": d2},
        {"line_no": 20, "business_code": xz1 + "1010301003", "description": "特别严重", "observed_at": d2},
        {"line_no": 21, "business_code": qh1 + "2010401001", "description": "6座", "observed_at": d2},
        {"line_no": 22, "business_code": sc1 + "2030405001", "description": "14台", "observed_at": d2},
        {"line_no": 23, "business_code": he1 + "1800406001", "description": "9处", "observed_at": d2},
        # 1 天前与今天（24h 窗口内）：确保「24 小时」「7 天」「实时窗口」均有丰富实测数据
        {"line_no": 24, "business_code": sc1 + "2020502003", "description": "严重", "observed_at": d1},
        {"line_no": 25, "business_code": gs1 + "1200501001", "description": "185万元", "observed_at": d1},
        {"line_no": 26, "business_code": yn1 + "1800503001", "description": "240万元", "observed_at": d1},
        {"line_no": 27, "business_code": bj1 + "1800304001", "description": "85平方米", "observed_at": h6},
        {"line_no": 28, "business_code": sn1 + "2000303001", "description": "430平方米", "observed_at": h6},
        {"line_no": 29, "business_code": he1 + "1010101003", "description": "5.1级", "observed_at": h2},
        {"line_no": 30, "business_code": xz1 + "1000101003", "description": "6.8级", "observed_at": h2},
        {"line_no": 31, "business_code": xz1 + "1010202001", "description": "27人", "observed_at": h2},
        {"line_no": 32, "business_code": xj1 + "2030405001", "description": "11座", "observed_at": h1},
        {"line_no": 33, "business_code": sn1 + "2020502003", "description": "中等", "observed_at": h1},
        {"line_no": 34, "business_code": bj1 + "2000401001", "description": "3条", "observed_at": h1},
        # 超时效归档样例（45 天前）+ 软错误待校核（单位错配）+ 硬错误隔离（35 位截断）
        {"line_no": 35, "business_code": qh1 + "1010303001", "description": "99平方米", "observed_at": d45},
        {"line_no": 36, "business_code": qh1 + "1010201001", "description": "500平方米", "observed_at": h2},
        {"line_no": 37, "business_code": sc1 + "101030200", "description": "300平方米"},
    ]
    st, _ = api_call(args.base, "/ingest/requests", "POST", {"request_no": batch_no, "items": items}, provider)
    assert st in (200, 202, 207), f"批次提交失败: {st}"
    st, batch_res = wait_batch(args.base, batch_no, provider)
    print(f"[1/7] 文本混合批次 {batch_no} 完成 (HTTP {st}): 有效 {batch_res['data']['success_count'] - batch_res['data']['review_count']} / 待校核 {batch_res['data']['review_count']} / 隔离 {batch_res['data']['failed_count']}")

    # Run archive once so the 45-day-old record enters archive view
    st, arc = api_call(args.base, "/archive/run", "POST", {}, admin)
    print(f"[2/7] 超窗归档扫描完成：归档 {arc['data']['archived_count']} 条（可用于测试归档筛选与恢复）")

    # Upload 6 geotagged PNG images across 6 provinces + 1 real playable WAV audio
    media_specs = [
        (qh1 + "1011302001", (13, 110, 97), 98.21, 34.62, "青海玛多现场航拍样例坐标"),
        (sc1 + "1001502001", (37, 99, 166), 102.08, 29.59, "四川泸定滑坡点教学样例坐标"),
        (gs1 + "2011301001", (217, 119, 6), 102.79, 35.70, "甘肃积石山民房勘察坐标"),
        (yn1 + "1201301001", (181, 69, 47), 99.87, 25.67, "云南漾濞农房核查坐标"),
        (xj1 + "1001405001", (31, 95, 133), 78.63, 41.26, "新疆乌什变电站巡检坐标"),
        (xz1 + "1011302001", (107, 92, 165), 87.45, 28.50, "西藏定日震区现场坐标"),
    ]
    for code, rgb, lon, lat, coord_src in media_specs:
        upload_media(args.base, admin, code, "png", "image/png", make_png(rgb), lon, lat, coord_src)
    st, wav_res = upload_media(args.base, admin, qh1 + "1012203002", "wav", "audio/wav",
                               make_wav_chime(), 98.24, 34.60, "青海玛多现场语音样例坐标")
    assert st == 201, f"WAV 上传失败: {wav_res}"
    print(f"[3/7] 多媒体接入完成：6 张跨省带坐标 PNG 图片 + 1 段可播放 2 秒 WAV 音频（记录 #{wav_res['data']['record_id']}）")

    # Create a v2 correction on Qinghai Maduo brick-wood area record
    _, recs = api_call(args.base, "/records?mode=all&disaster_type_code=302&carrier_code=0&region_prefix=632626200206", headers=admin)
    target = next((r for r in recs["data"]["records"] if r["business_code"] == qh1 + "1010302001"), None)
    if target and target["version_no"] == 1:
        st, corr = api_call(args.base, f"/records/{target['record_id']}/corrections", "POST", {
            "base_version": 1, "indicator_value": "560", "unit": "平方米", "reason": "无人机航拍复核修正面积"
        }, admin)
        assert st == 200, corr
        print(f"[4/7] 版本纠错完成：记录 #{target['record_id']} 生成 v2（详情抽屉可点击 v1/v2 切换对比）")
    else:
        print("[4/7] 版本纠错记录已存在，跳过重复纠错")

    # Create demo MANAGER, ANALYST & REQUESTER accounts + generate 1 real ACCESS_DENIED audit log
    for user, role, prefix in [
        ("demo-manager", "MANAGER", "632626"),
        ("demo-analyst", "ANALYST", "632626"),
        ("demo-requester", "REQUESTER", "632626"),
    ]:
        st, _ = api_call(args.base, f"/accounts/{user}", "PUT", {
            "role": role, "region_prefix": prefix, "enabled": True, "password": args.demo_password
        }, admin)
        assert st == 200
    _, alogin = api_call(args.base, "/auth/login", "POST", {"username": "demo-analyst", "password": args.demo_password})
    analyst = {"Authorization": "Bearer " + alogin["data"]["token"]}
    api_call(args.base, "/audit/events", headers=analyst)  # Deliberate 403 -> audited as ACCESS_DENIED
    print("[5/7] 角色账户就绪：demo-manager / demo-analyst / demo-requester（青海范围），并已写入 1 条 ACCESS_DENIED 越权审计")

    # Create output snapshot for both admin and demo-requester (includes PNG & WAV media_ref)
    out_no = f"OUT-DEMO-{tag}"
    api_call(args.base, "/outputs", "POST", {
        "request_no": out_no, "receiver": "应急指挥态势大屏", "filter": {"mode": "all", "quality_status": "有效"}
    }, admin)
    _, rlogin = api_call(args.base, "/auth/login", "POST", {"username": "demo-requester", "password": args.demo_password})
    requester = {"Authorization": "Bearer " + rlogin["data"]["token"]}
    api_call(args.base, "/outputs", "POST", {
        "request_no": f"REQ-QH-{tag}", "receiver": "青海省应急厅接口", "filter": {"mode": "all", "quality_status": "有效"}
    }, requester)
    print(f"[6/7] 外部输出冻结快照已创建：{out_no}（含 PNG/WAV 授权 media_ref）")

    # Create M12 baseline backup
    st, bk = api_call(args.base, "/backups", "POST", {"note": "手测演示基线全量快照"}, admin)
    assert st == 201, bk
    print(f"[7/7] M12 基线全量备份完成：备份 #{bk['data']['backup_id']}（记录 {bk['data']['record_count']}，媒体 {bk['data']['media_count']}，SHA-256 {bk['data']['checksum'][:16]}…）")
    print("\n全部演示数据灌入完成！可直接打开浏览器按需体验全部 11 个视图。")


if __name__ == "__main__":
    main()

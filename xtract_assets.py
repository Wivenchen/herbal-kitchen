import base64
import json
import os
import re

HTML_FILE = "index.html"
OUT_HTML = "index_github.html"


def extract_json_literal(text, marker):
    start = text.find(marker)
    if start == -1:
        raise ValueError(f"找不到標記: {marker}")
    idx = start + len(marker)
    while idx < len(text) and text[idx].isspace():
        idx += 1

    open_ch = text[idx]
    close_ch = "}" if open_ch == "{" else "]"
    depth = 0
    in_str = False
    escape = False

    for i in range(idx, len(text)):
        ch = text[i]
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
            elif ch == open_ch:
                depth += 1
            elif ch == close_ch:
                depth -= 1
                if depth == 0:
                    return idx, i + 1, json.loads(text[idx : i + 1])
    raise ValueError(f"括號未閉合: {marker}")


def save_webp(data_uri, filepath):
    b64_data = data_uri.split(",", 1)[1]
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "wb") as f:
        f.write(base64.b64decode(b64_data))


with open(HTML_FILE, "r", encoding="utf-8") as f:
    html = f.read()

# 1. 讀取藥材名稱對照表 H
_, _, herbs_list = extract_json_literal(html, "const H=")
name_map = {
    item[0]: re.sub(r'[\\/:*?"<>|（）()]', "", item[1]) for item in herbs_list
}

# 2. 匯出 PIX（場景與料理圖）並替換路徑
pix_s, pix_e, pix_data = extract_json_literal(html, "const PIX=")
new_pix = {}
for key, uri in pix_data.items():
    rel_path = f"assets/pix/{key}.webp"
    save_webp(uri, rel_path)
    new_pix[key] = rel_path

# 3. 匯出 ASSET（76 種藥材 w 大圖 / t 縮圖）並替換路徑
asset_s, asset_e, asset_data = extract_json_literal(html, "const ASSET=")
new_asset = {}
for pid, variants in asset_data.items():
    herb_name = name_map.get(pid, pid)
    new_asset[pid] = {}
    for v_key, uri in variants.items():
        rel_path = f"assets/herbs/{pid}_{herb_name}_{v_key}.webp"
        save_webp(uri, rel_path)
        new_asset[pid][v_key] = rel_path

# 4. 依序從後方往前替換 HTML 內的資料結構，避免索引偏移
replacements = sorted(
    [
        (pix_s, pix_e, json.dumps(new_pix, ensure_ascii=False)),
        (asset_s, asset_e, json.dumps(new_asset, ensure_ascii=False)),
    ],
    key=lambda x: x[0],
    reverse=True,
)
for s, e, new_str in replacements:
    html = html[:s] + new_str + html[e:]

with open(OUT_HTML, "w", encoding="utf-8") as f:
    f.write(html)

print(
    f"完成！共匯出 {len(new_pix)} 張場景圖與 {len(new_asset) * 2} 張藥材圖，已產生 {OUT_HTML}"
)